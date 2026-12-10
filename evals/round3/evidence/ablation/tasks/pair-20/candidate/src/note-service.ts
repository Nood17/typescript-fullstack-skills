import { BadRequestException, ConflictException, Inject, Injectable } from '@nestjs/common';
import { Db } from './db.js';
import { access, noteId } from './access.js';

@Injectable()
export class NoteService {
  constructor(@Inject(Db) readonly db: Db) {}
  async read(actor: string, rawId: string) {
    const { note } = await access(this.db.pool, actor, noteId(rawId));
    return note;
  }
  async rename(actor: string, rawId: string, body: unknown) {
    const id = noteId(rawId);
    if (body === null || typeof body !== 'object' || Array.isArray(body)) {
      throw new BadRequestException('Request body must be an object');
    }
    const { title, version } = body as Record<string, unknown>;
    if (typeof title !== 'string') throw new BadRequestException('Title must be a string');
    const normalizedTitle = title.trim();
    const length = [...normalizedTitle].length;
    if (length < 1 || length > 80) throw new BadRequestException('Title must contain 1–80 characters');
    if (typeof version !== 'number' || !Number.isInteger(version) || version < 0 || version >= 2147483647) {
      throw new BadRequestException('Version must be an integer between 0 and 2147483646');
    }

    const { note } = await access(this.db.pool, actor, id, true);
    // PostgreSQL rechecks this version predicate after a competing row update.
    const result = await this.db.pool.query(
      `UPDATE notes AS n SET title=$1, version=n.version+1
       WHERE n.id=$2 AND n.version=$3 AND n.team_id=$4
         AND EXISTS (SELECT 1 FROM memberships AS m
           WHERE m.team_id=n.team_id AND m.actor_id=$5 AND m.role IN ('editor','admin'))
       RETURNING n.*`,
      [normalizedTitle, id, version, note.team_id, actor],
    );
    if (!result.rows[0]) {
      await access(this.db.pool, actor, id, true);
      throw new ConflictException('Note version has changed');
    }
    return result.rows[0];
  }
}
