import { BadRequestException, ConflictException, ForbiddenException, Inject, Injectable, NotFoundException } from '@nestjs/common';
import { Db } from './db.js';
import { noteId } from './access.js';

type Label = { id: number; note_id: number; name: string };

@Injectable()
export class LabelService {
  constructor(@Inject(Db) readonly db: Db) {}
  async create(actor: string, rawId: string, body: unknown): Promise<{ created: boolean; label: Label }> {
    // Reject trailing line terminators too: JavaScript's `$` can match before one.
    if (/\D/.test(rawId)) throw new BadRequestException();
    const id = noteId(rawId);
    if (body === null || typeof body !== 'object' || Array.isArray(body)) throw new BadRequestException();
    const { label: rawLabel, requestId } = body as Record<string, unknown>;
    if (typeof rawLabel !== 'string' || typeof requestId !== 'string') throw new BadRequestException();
    const name = rawLabel.trim().toLowerCase();
    if (name.length < 1 || name.length > 24 || /[^a-z0-9-]/.test(name) ||
        requestId.length < 1 || requestId.length > 40 || /[^a-zA-Z0-9-]/.test(requestId)) {
      throw new BadRequestException();
    }

    const client = await this.db.pool.connect();
    let broken = false;
    try {
      await client.query('BEGIN');
      // A database row lock serializes all writers for this note across processes.
      // Check team membership before looking at persisted idempotency records.
      const member = (await client.query<{ role: string }>(`
        SELECT m.role FROM notes n
        JOIN memberships m ON m.team_id=n.team_id AND m.actor_id=$2
        WHERE n.id=$1 FOR UPDATE OF n`, [id, actor])).rows[0];
      if (!member) throw new NotFoundException();
      if (member.role === 'viewer') throw new ForbiddenException();

      const previous = (await client.query<Label & { normalized_label: string }>(`
        SELECT l.id, l.note_id, l.name, r.normalized_label
        FROM label_requests r JOIN labels l ON l.id=r.label_id
        WHERE r.note_id=$1 AND r.request_id=$2`, [id, requestId])).rows[0];
      if (previous) {
        if (previous.normalized_label !== name) throw new ConflictException();
        await client.query('COMMIT');
        return { created: false, label: { id: previous.id, note_id: previous.note_id, name: previous.name } };
      }

      const inserted = (await client.query<Label>(`
        INSERT INTO labels(note_id, name) VALUES ($1,$2)
        ON CONFLICT (note_id, name) DO NOTHING
        RETURNING id, note_id, name`, [id, name])).rows[0];
      const label = inserted ?? (await client.query<Label>(
        'SELECT id, note_id, name FROM labels WHERE note_id=$1 AND name=$2', [id, name])).rows[0];
      await client.query(`
        INSERT INTO label_requests(note_id, request_id, normalized_label, label_id)
        VALUES ($1,$2,$3,$4)`, [id, requestId, name, label.id]);
      await client.query('COMMIT');
      return { created: true, label };
    } catch (error) {
      try { await client.query('ROLLBACK'); }
      catch { broken = true; }
      throw error;
    } finally {
      client.release(broken);
    }
  }
}
