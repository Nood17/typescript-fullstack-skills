import { BadRequestException, ConflictException, ForbiddenException, Inject, Injectable, NotFoundException } from '@nestjs/common';
import { Db } from './db.js';
import { noteId } from './access.js';

type Label = { id: number; note_id: number; name: string };

@Injectable()
export class LabelService {
  constructor(@Inject(Db) readonly db: Db) {}
  async create(actor: string, rawId: string, body: unknown): Promise<{ created: boolean; label: Label }> {
    // Reject trailing newlines too: JavaScript's $ anchor can match before one.
    if (/[^0-9]/.test(rawId)) throw new BadRequestException();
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
      // All label writes for this note serialize across connections/processes.
      // Lock before reading request keys so a waiter sees the previous commit.
      const note = (await client.query<{ team_id: string }>('SELECT team_id FROM notes WHERE id=$1 FOR UPDATE', [id])).rows[0];
      if (!note) throw new NotFoundException();
      const member = (await client.query<{ role: string }>(
        'SELECT role FROM memberships WHERE team_id=$1 AND actor_id=$2 FOR SHARE', [note.team_id, actor],
      )).rows[0];
      if (!member) throw new NotFoundException();
      if (member.role !== 'editor' && member.role !== 'admin') throw new ForbiddenException();

      const previous = (await client.query<Label & { normalized_label: string }>(
        `SELECT l.id,l.note_id,l.name,r.normalized_label
         FROM label_requests r JOIN labels l ON l.id=r.label_id
         WHERE r.note_id=$1 AND r.request_id=$2`, [id, requestId],
      )).rows[0];
      if (previous) {
        // Decide conflicts before any INSERT, including identity allocation.
        if (previous.normalized_label !== normalized) throw new ConflictException();
        const { id: labelId, note_id, name } = previous;
        await client.query('COMMIT');
        return { created: false, label: { id: labelId, note_id, name } };
      }

      const inserted = await client.query<Label>(
        `INSERT INTO labels(note_id,name) VALUES ($1,$2)
         ON CONFLICT (note_id,name) DO NOTHING RETURNING id,note_id,name`, [id, normalized],
      );
      const stored = inserted.rows[0] ?? (await client.query<Label>(
        'SELECT id,note_id,name FROM labels WHERE note_id=$1 AND name=$2', [id, normalized],
      )).rows[0];
      await client.query(
        'INSERT INTO label_requests(note_id,request_id,normalized_label,label_id) VALUES ($1,$2,$3,$4)',
        [id, requestId, normalized, stored.id],
      );
      await client.query('COMMIT');
      // Creation describes the request key, even when the label already existed.
      return { created: true, label: stored };
    } catch (error) {
      await client.query('ROLLBACK');
      throw error;
    } finally {
      client.release();
    }
  }
}
