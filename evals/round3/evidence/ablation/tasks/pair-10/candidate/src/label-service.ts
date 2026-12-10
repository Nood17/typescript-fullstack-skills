import { BadRequestException, ConflictException, ForbiddenException, Inject, Injectable, NotFoundException } from '@nestjs/common';
import { Db } from './db.js';
import { noteId } from './access.js';

type Label = { id: number; note_id: number; name: string };

@Injectable()
export class LabelService {
  constructor(@Inject(Db) readonly db: Db) {}
  async create(actor: string, rawId: string, body: unknown): Promise<{ created: boolean; label: Label }> {
    if (/[^0-9]/.test(rawId)) throw new BadRequestException();
    const id = noteId(rawId);
    if (body === null || typeof body !== 'object' || Array.isArray(body)) throw new BadRequestException();
    const { label, requestId } = body as { label?: unknown; requestId?: unknown };
    if (typeof label !== 'string' || typeof requestId !== 'string') throw new BadRequestException();
    const normalized = label.trim().toLowerCase();
    if (normalized.length < 1 || normalized.length > 24 || /[^a-z0-9-]/.test(normalized)
      || requestId.length < 1 || requestId.length > 40 || /[^a-zA-Z0-9-]/.test(requestId)) {
      throw new BadRequestException();
    }

    const client = await this.db.pool.connect();
    try {
      await client.query('BEGIN ISOLATION LEVEL READ COMMITTED');
      // Serialize writers for this note across connections and processes. The next
      // statement then sees the preceding writer's committed request record.
      const permitted = await client.query<{ role: string }>(
        `SELECT m.role FROM notes n
         JOIN memberships m ON m.team_id = n.team_id AND m.actor_id = $2
         WHERE n.id = $1 FOR UPDATE OF n`, [id, actor]);
      if (!permitted.rows.length) throw new NotFoundException();
      if (permitted.rows[0].role === 'viewer') throw new ForbiddenException();

      const previous = await client.query<Label & { normalized_label: string }>(
        `SELECT l.id, l.note_id, l.name, r.normalized_label
         FROM label_requests r JOIN labels l ON l.id = r.label_id
         WHERE r.note_id = $1 AND r.request_id = $2`, [id, requestId]);
      const replay = previous.rows[0];
      if (replay) {
        // Check before any INSERT, so a conflicting payload has no write effects.
        if (replay.normalized_label !== normalized) throw new ConflictException();
        await client.query('COMMIT');
        return { created: false, label: { id: replay.id, note_id: replay.note_id, name: replay.name } };
      }

      await client.query(
        'INSERT INTO labels (note_id, name) VALUES ($1, $2) ON CONFLICT (note_id, name) DO NOTHING',
        [id, normalized]);
      const saved = (await client.query<Label>(
        'SELECT id, note_id, name FROM labels WHERE note_id = $1 AND name = $2', [id, normalized])).rows[0];
      await client.query(
        'INSERT INTO label_requests (note_id, request_id, normalized_label, label_id) VALUES ($1, $2, $3, $4)',
        [id, requestId, normalized, saved.id]);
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
