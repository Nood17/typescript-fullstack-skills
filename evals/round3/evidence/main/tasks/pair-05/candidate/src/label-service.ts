import { BadRequestException, ConflictException, ForbiddenException, Inject, Injectable, NotFoundException, UnauthorizedException } from '@nestjs/common';
import { Db } from './db.js';
import { noteId } from './access.js';

@Injectable()
export class LabelService {
  constructor(@Inject(Db) readonly db: Db) {}
  async create(actor: string, rawId: string, body: unknown): Promise<{ created: boolean; label: { id: number; note_id: number; name: string } }> {
    if (!actor?.trim()) throw new UnauthorizedException();
    if (/[^0-9]/.test(rawId)) throw new BadRequestException();
    const id = noteId(rawId);
    if (body === null || typeof body !== 'object' || Array.isArray(body)) throw new BadRequestException();
    const { label, requestId } = body as Record<string, unknown>;
    if (typeof label !== 'string' || typeof requestId !== 'string') throw new BadRequestException();
    const name = label.trim().toLowerCase();
    if (name.length < 1 || name.length > 24 || /[^a-z0-9-]/.test(name)) throw new BadRequestException();
    if (requestId.length < 1 || requestId.length > 40 || /[^a-zA-Z0-9-]/.test(requestId)) throw new BadRequestException();

    const client = await this.db.pool.connect();
    try {
      await client.query('BEGIN');
      // Every writer for this note takes the same database lock, across processes.
      // Check authorization and request conflicts before changing either table.
      const note = (await client.query('SELECT team_id FROM notes WHERE id=$1 FOR UPDATE', [id])).rows[0];
      if (!note) throw new NotFoundException();
      const member = (await client.query('SELECT role FROM memberships WHERE team_id=$1 AND actor_id=$2', [note.team_id, actor])).rows[0];
      if (!member) throw new NotFoundException();
      if (member.role !== 'editor' && member.role !== 'admin') throw new ForbiddenException();

      const request = (await client.query('SELECT normalized_label, label_id FROM label_requests WHERE note_id=$1 AND request_id=$2', [id, requestId])).rows[0];
      if (request) {
        if (request.normalized_label !== name) throw new ConflictException();
        const original = (await client.query('SELECT id, note_id, name FROM labels WHERE id=$1', [request.label_id])).rows[0];
        await client.query('COMMIT');
        return { created: false, label: original };
      }

      const inserted = await client.query('INSERT INTO labels (note_id, name) VALUES ($1, $2) ON CONFLICT (note_id, name) DO NOTHING RETURNING id, note_id, name', [id, name]);
      const saved = inserted.rows[0] ?? (await client.query('SELECT id, note_id, name FROM labels WHERE note_id=$1 AND name=$2', [id, name])).rows[0];
      await client.query('INSERT INTO label_requests (note_id, request_id, normalized_label, label_id) VALUES ($1, $2, $3, $4)', [id, requestId, name, saved.id]);
      await client.query('COMMIT');
      return { created: true, label: saved };
    } catch (error) {
      await client.query('ROLLBACK');
      throw error;
    } finally {
      client.release();
    }
  }
}
