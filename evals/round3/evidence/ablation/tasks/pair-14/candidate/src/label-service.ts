import { BadRequestException, ConflictException, ForbiddenException, Inject, Injectable, NotFoundException } from '@nestjs/common';
import { Db } from './db.js';
import { noteId } from './access.js';

@Injectable()
export class LabelService {
  constructor(@Inject(Db) readonly db: Db) {}
  async create(actor: string, rawId: string, body: unknown): Promise<{ created: boolean; label: { id: number; note_id: number; name: string } }> {
    const id = noteId(rawId);
    if (body === null || typeof body !== 'object' || Array.isArray(body)) throw new BadRequestException();
    const { label, requestId } = body as Record<string, unknown>;
    if (typeof label !== 'string' || typeof requestId !== 'string') throw new BadRequestException();
    const normalized = label.trim().toLowerCase();
    if (normalized.length < 1 || normalized.length > 24 || /[^a-z0-9-]/.test(normalized)
      || requestId.length < 1 || requestId.length > 40 || /[^a-zA-Z0-9-]/.test(requestId)) {
      throw new BadRequestException();
    }

    const client = await this.db.pool.connect();
    try {
      await client.query('BEGIN ISOLATION LEVEL READ COMMITTED');
      // All requests for a note take this lock before reading either labels table.
      // The next statements see the preceding transaction's committed request key.
      const permission = (await client.query(
        `SELECT m.role FROM notes n
         JOIN memberships m ON m.team_id=n.team_id AND m.actor_id=$2
         WHERE n.id=$1 FOR UPDATE OF n`, [id, actor],
      )).rows[0];
      if (!permission) throw new NotFoundException();
      if (permission.role === 'viewer') throw new ForbiddenException();

      const previous = (await client.query(
        `SELECT r.normalized_label, l.id, l.note_id, l.name
         FROM label_requests r JOIN labels l ON l.id=r.label_id
         WHERE r.note_id=$1 AND r.request_id=$2`, [id, requestId],
      )).rows[0];
      if (previous) {
        if (previous.normalized_label !== normalized) throw new ConflictException();
        await client.query('COMMIT');
        return { created: false, label: { id: previous.id, note_id: previous.note_id, name: previous.name } };
      }

      const inserted = await client.query(
        `INSERT INTO labels (note_id, name) VALUES ($1, $2)
         ON CONFLICT (note_id, name) DO NOTHING RETURNING id, note_id, name`, [id, normalized],
      );
      const saved = inserted.rows[0] ?? (await client.query(
        'SELECT id, note_id, name FROM labels WHERE note_id=$1 AND name=$2', [id, normalized],
      )).rows[0];
      await client.query(
        `INSERT INTO label_requests (note_id, request_id, normalized_label, label_id)
         VALUES ($1, $2, $3, $4)`, [id, requestId, normalized, saved.id],
      );
      await client.query('COMMIT');
      return { created: true, label: { id: saved.id, note_id: saved.note_id, name: saved.name } };
    } catch (error) {
      await client.query('ROLLBACK');
      throw error;
    } finally {
      client.release();
    }
  }
}
