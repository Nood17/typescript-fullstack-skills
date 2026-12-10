import { BadRequestException, ConflictException, ForbiddenException, Inject, Injectable, NotFoundException } from '@nestjs/common';
import { Db } from './db.js';
import { noteId } from './access.js';

@Injectable()
export class LabelService {
  constructor(@Inject(Db) readonly db: Db) {}
  async create(actor: string, rawId: string, body: unknown): Promise<{ created: boolean; label: { id: number; note_id: number; name: string } }> {
    // Keep the existing integer validation, including its HTTP exception type.
    if (/[^0-9]/.test(rawId)) throw new BadRequestException();
    const id = noteId(rawId);
    if (!body || typeof body !== 'object' || Array.isArray(body)) throw new BadRequestException();
    const { label: rawLabel, requestId } = body as Record<string, unknown>;
    if (typeof rawLabel !== 'string' || typeof requestId !== 'string') throw new BadRequestException();
    const name = rawLabel.trim().toLowerCase();
    if (name.length < 1 || name.length > 24 || /[^a-z0-9-]/.test(name)
      || requestId.length < 1 || requestId.length > 40 || /[^a-zA-Z0-9-]/.test(requestId)) {
      throw new BadRequestException();
    }

    const client = await this.db.pool.connect();
    try {
      await client.query('BEGIN');
      // A database row lock serializes this note across connections/processes.
      // Acquire it before reading request keys; release only on commit/rollback.
      const note = (await client.query('SELECT team_id FROM notes WHERE id=$1 FOR UPDATE', [id])).rows[0];
      if (!note) throw new NotFoundException();
      const member = (await client.query('SELECT role FROM memberships WHERE team_id=$1 AND actor_id=$2', [note.team_id, actor])).rows[0];
      if (!member) throw new NotFoundException();
      if (member.role !== 'admin' && member.role !== 'editor') throw new ForbiddenException();

      const previous = (await client.query('SELECT normalized_label, label_id FROM label_requests WHERE note_id=$1 AND request_id=$2', [id, requestId])).rows[0];
      if (previous) {
        // Check conflicts before issuing any write, including label insertion.
        if (previous.normalized_label !== name) throw new ConflictException();
        const label = (await client.query('SELECT id, note_id, name FROM labels WHERE id=$1', [previous.label_id])).rows[0];
        await client.query('COMMIT');
        return { created: false, label };
      }

      const inserted = await client.query('INSERT INTO labels(note_id,name) VALUES ($1,$2) ON CONFLICT (note_id,name) DO NOTHING RETURNING id, note_id, name', [id, name]);
      const label = inserted.rows[0] ?? (await client.query('SELECT id, note_id, name FROM labels WHERE note_id=$1 AND name=$2', [id, name])).rows[0];
      await client.query('INSERT INTO label_requests(note_id,request_id,normalized_label,label_id) VALUES ($1,$2,$3,$4)', [id, requestId, name, label.id]);
      await client.query('COMMIT');
      return { created: true, label };
    } catch (error) {
      await client.query('ROLLBACK');
      throw error;
    } finally {
      client.release();
    }
  }
}
