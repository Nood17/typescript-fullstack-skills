import { BadRequestException, ConflictException, ForbiddenException, Inject, Injectable, NotFoundException, UnauthorizedException } from '@nestjs/common';
import { Db } from './db.js';
import { noteId } from './access.js';

@Injectable()
export class LabelService {
  constructor(@Inject(Db) readonly db: Db) {}
  async create(actor: string, rawId: string, body: unknown): Promise<{ created: boolean; label: { id: number; note_id: number; name: string } }> {
    if (!actor?.trim()) throw new UnauthorizedException();
    const id = noteId(rawId);
    if (body === null || typeof body !== 'object' || Array.isArray(body)) throw new BadRequestException();
    const { label, requestId } = body as Record<string, unknown>;
    if (typeof label !== 'string' || typeof requestId !== 'string') throw new BadRequestException();
    const normalized = label.trim().toLowerCase();
    if (!/^[a-z0-9-]{1,24}$/.test(normalized) || !/^[a-zA-Z0-9-]{1,40}$/.test(requestId)) {
      throw new BadRequestException();
    }

    const client = await this.db.pool.connect();
    try {
      await client.query('BEGIN');
      // All label requests for a note take the same row lock before inspecting
      // request keys. At READ COMMITTED, a waiter then sees the committed winner.
      const permitted = (await client.query(
        `SELECT m.role FROM notes n
         JOIN memberships m ON m.team_id=n.team_id AND m.actor_id=$2
         WHERE n.id=$1 FOR UPDATE OF n`, [id, actor.trim()],
      )).rows[0];
      if (!permitted) throw new NotFoundException();
      if (permitted.role === 'viewer') throw new ForbiddenException();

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

      const inserted = (await client.query(
        `INSERT INTO labels(note_id,name) VALUES ($1,$2)
         ON CONFLICT (note_id,name) DO NOTHING RETURNING id,note_id,name`, [id, normalized],
      )).rows[0];
      const stored = inserted ?? (await client.query(
        'SELECT id,note_id,name FROM labels WHERE note_id=$1 AND name=$2', [id, normalized],
      )).rows[0];
      await client.query(
        'INSERT INTO label_requests(note_id,request_id,normalized_label,label_id) VALUES ($1,$2,$3,$4)',
        [id, requestId, normalized, stored.id],
      );
      await client.query('COMMIT');
      return { created: true, label: stored };
    } catch (error) {
      await client.query('ROLLBACK');
      throw error;
    } finally {
      client.release();
    }
  }
}
