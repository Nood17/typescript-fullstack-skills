import { BadRequestException, ConflictException, ForbiddenException, Inject, Injectable, NotFoundException } from '@nestjs/common';
import { Db } from './db.js';
import { noteId } from './access.js';

type Label = { id: number; note_id: number; name: string };

@Injectable()
export class LabelService {
  constructor(@Inject(Db) readonly db: Db) {}
  async create(actor: string, rawId: string, body: unknown): Promise<{ created: boolean; label: Label }> {
    // Reject trailing newlines too: JavaScript's `$` anchor can match before one.
    if (/[^0-9]/.test(rawId)) throw new BadRequestException();
    const id = noteId(rawId);
    if (body === null || typeof body !== 'object' || Array.isArray(body)) throw new BadRequestException();
    const { label, requestId } = body as { label?: unknown; requestId?: unknown };
    if (typeof label !== 'string' || typeof requestId !== 'string') throw new BadRequestException();
    const name = label.trim().toLowerCase();
    if (name.length < 1 || name.length > 24 || /[^a-z0-9-]/.test(name) ||
      requestId.length < 1 || requestId.length > 40 || /[^a-zA-Z0-9-]/.test(requestId)) {
      throw new BadRequestException();
    }

    const client = await this.db.pool.connect();
    let discard = false;
    try {
      await client.query('BEGIN');
      // Every writer locks the same durable note before reading request keys.
      // NO KEY UPDATE serializes these calls without blocking FK key-share locks.
      const membership = (await client.query<{ role: string }>(
        `SELECT m.role FROM notes n
         JOIN memberships m ON m.team_id = n.team_id AND m.actor_id = $2
         WHERE n.id = $1 FOR NO KEY UPDATE OF n`, [id, actor],
      )).rows[0];
      if (!membership) throw new NotFoundException();
      if (membership.role !== 'editor' && membership.role !== 'admin') throw new ForbiddenException();

      const prior = (await client.query<Label & { normalized_label: string }>(
        `SELECT l.id, l.note_id, l.name, r.normalized_label
         FROM label_requests r JOIN labels l ON l.id = r.label_id
         WHERE r.note_id = $1 AND r.request_id = $2`, [id, requestId],
      )).rows[0];
      if (prior) {
        // Detect conflicts before attempting any INSERT, including label creation.
        if (prior.normalized_label !== name) throw new ConflictException();
        await client.query('COMMIT');
        return { created: false, label: { id: prior.id, note_id: prior.note_id, name: prior.name } };
      }

      const inserted = (await client.query<Label>(
        `INSERT INTO labels(note_id, name) VALUES ($1, $2)
         ON CONFLICT (note_id, name) DO NOTHING RETURNING id, note_id, name`, [id, name],
      )).rows[0];
      const stored = inserted ?? (await client.query<Label>(
        'SELECT id, note_id, name FROM labels WHERE note_id = $1 AND name = $2', [id, name],
      )).rows[0];
      await client.query(
        'INSERT INTO label_requests(note_id, request_id, normalized_label, label_id) VALUES ($1, $2, $3, $4)',
        [id, requestId, name, stored.id],
      );
      await client.query('COMMIT');
      return { created: true, label: stored };
    } catch (error) {
      try { await client.query('ROLLBACK'); }
      catch { discard = true; }
      throw error;
    } finally {
      client.release(discard);
    }
  }
}
