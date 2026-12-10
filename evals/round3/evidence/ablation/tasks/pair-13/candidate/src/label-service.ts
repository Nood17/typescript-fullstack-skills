import { BadRequestException, ConflictException, ForbiddenException, Inject, Injectable, NotFoundException } from '@nestjs/common';
import { Db } from './db.js';
import { noteId } from './access.js';

type Label = { id: number; note_id: number; name: string };

@Injectable()
export class LabelService {
  constructor(@Inject(Db) readonly db: Db) {}
  async create(actor: string, rawId: string, body: unknown): Promise<{ created: boolean; label: Label }> {
    // Reject trailing line breaks too; the shared ID parser uses a permissive $ anchor.
    if (/[^0-9]/.test(rawId)) throw new BadRequestException();
    const id = noteId(rawId);
    if (body === null || typeof body !== 'object' || Array.isArray(body)) throw new BadRequestException();
    const { label: rawLabel, requestId } = body as { label?: unknown; requestId?: unknown };
    if (typeof rawLabel !== 'string' || typeof requestId !== 'string') throw new BadRequestException();
    const name = rawLabel.trim().toLowerCase();
    if (name.length < 1 || name.length > 24 || /[^a-z0-9-]/.test(name)
      || requestId.length < 1 || requestId.length > 40 || /[^a-zA-Z0-9-]/.test(requestId)) {
      throw new BadRequestException();
    }

    const client = await this.db.pool.connect();
    try {
      await client.query('BEGIN');
      // Every writer locks the parent first, including when no label/request row exists.
      // This serializes the request-key check across processes, scoped to this note.
      const membership = (await client.query<{ role: string }>(`
        SELECT m.role FROM notes n
        JOIN memberships m ON m.team_id = n.team_id AND m.actor_id = $2
        WHERE n.id = $1 FOR UPDATE OF n`, [id, actor])).rows[0];
      if (!membership) throw new NotFoundException();
      if (membership.role === 'viewer') throw new ForbiddenException();

      const previous = (await client.query<Label & { normalized_label: string }>(`
        SELECT l.id, l.note_id, l.name, r.normalized_label
        FROM label_requests r JOIN labels l ON l.id = r.label_id
        WHERE r.note_id = $1 AND r.request_id = $2`, [id, requestId])).rows[0];
      let result: { created: boolean; label: Label };
      if (previous) {
        if (previous.normalized_label !== name) throw new ConflictException();
        result = { created: false, label: { id: previous.id, note_id: previous.note_id, name: previous.name } };
      } else {
        const inserted = await client.query<Label>(`
          INSERT INTO labels (note_id, name) VALUES ($1, $2)
          ON CONFLICT (note_id, name) DO NOTHING RETURNING id, note_id, name`, [id, name]);
        // A separate statement also sees an existing row after a unique-key wait.
        const label = inserted.rows[0] ?? (await client.query<Label>(
          'SELECT id, note_id, name FROM labels WHERE note_id = $1 AND name = $2', [id, name])).rows[0];
        await client.query(`
          INSERT INTO label_requests (note_id, request_id, normalized_label, label_id)
          VALUES ($1, $2, $3, $4)`, [id, requestId, name, label.id]);
        // created refers to the request's first successful processing, not label insertion.
        result = { created: true, label };
      }
      await client.query('COMMIT');
      return result;
    } catch (error) {
      await client.query('ROLLBACK');
      throw error;
    } finally {
      client.release();
    }
  }
}
