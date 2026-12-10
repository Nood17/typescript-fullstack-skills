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
      throw new BadRequestException();
    }
    const { title, version } = body as { title?: unknown; version?: unknown };
    if (typeof title !== 'string' || typeof version !== 'number' ||
        !Number.isInteger(version) || version < 0 || version >= 2147483647) {
      throw new BadRequestException();
    }
    const trimmed = title.trim();
    if ([...trimmed].length < 1 || [...trimmed].length > 80) {
      throw new BadRequestException();
    }
    await access(this.db.pool, actor, id, true);
    // PostgreSQL rechecks the version predicate after waiting for a competing update.
    const result = await this.db.pool.query(
      'UPDATE notes SET title=$1, version=version+1 WHERE id=$2 AND version=$3 RETURNING *',
      [trimmed, id, version],
    );
    if (result.rowCount === 0) throw new ConflictException('笔记已更新，请刷新后再修改');
    return result.rows[0];
  }
}
