import { BadRequestException, ConflictException, ForbiddenException, Inject, Injectable, NotFoundException } from '@nestjs/common';
import { Db } from './db.js';
import { noteId } from './access.js';

@Injectable()
export class LabelService {
  constructor(@Inject(Db) readonly db: Db) {}
  async create(actor: string, rawId: string, body: unknown): Promise<{ created: boolean; label: { id: number; note_id: number; name: string } }> {
    const id = noteId(rawId);
    if (body === null || typeof body !== 'object' || Array.isArray(body)) throw new BadRequestException();
    const { label, requestId } = body as { label?: unknown; requestId?: unknown };
    if (typeof label !== 'string' || typeof requestId !== 'string') throw new BadRequestException();
    const normalized = label.trim().toLowerCase();
    if (!/^[a-z0-9-]{1,24}$/.test(normalized) || !/^[a-zA-Z0-9-]{1,40}$/.test(requestId)) {
      throw new BadRequestException();
    }

    const client = await this.db.pool.connect();
    try {
      await client.query('BEGIN ISOLATION LEVEL READ COMMITTED');
      // All writers take this database lock before checking request keys. It also
      // serializes first use of different keys for the same label across processes.
      const membership = (await client.query(
        `SELECT m.role FROM notes n
         JOIN memberships m ON m.team_id = n.team_id AND m.actor_id = $2
         WHERE n.id = $1 FOR UPDATE OF n`, [id, actor],
      )).rows[0];
      if (!membership) throw new NotFoundException();
      if (membership.role !== 'editor' && membership.role !== 'admin') throw new ForbiddenException();

      const previous = (await client.query(
        'SELECT normalized_label, label_id FROM label_requests WHERE note_id = $1 AND request_id = $2',
        [id, requestId],
      )).rows[0];
      if (previous) {
        // Check before any INSERT so a conflicting replay changes no table.
        if (previous.normalized_label !== normalized) throw new ConflictException();
        const stored = (await client.query(
          'SELECT id, note_id, name FROM labels WHERE id = $1', [previous.label_id],
        )).rows[0];
        await client.query('COMMIT');
        return { created: false, label: stored };
      }

      const inserted = (await client.query(
        `INSERT INTO labels (note_id, name) VALUES ($1, $2)
         ON CONFLICT (note_id, name) DO NOTHING RETURNING id, note_id, name`, [id, normalized],
      )).rows[0];
      // A separate READ COMMITTED statement sees an existing label even if its
      // insertion was uncommitted when INSERT ... ON CONFLICT began.
      const stored = inserted ?? (await client.query(
        'SELECT id, note_id, name FROM labels WHERE note_id = $1 AND name = $2', [id, normalized],
      )).rows[0];
      await client.query(
        `INSERT INTO label_requests (note_id, request_id, normalized_label, label_id)
         VALUES ($1, $2, $3, $4)`, [id, requestId, normalized, stored.id],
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
