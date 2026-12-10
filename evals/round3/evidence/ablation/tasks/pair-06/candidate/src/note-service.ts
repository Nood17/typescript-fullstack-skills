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
      throw new BadRequestException('请求体必须为对象');
    }
    const { title, version } = body as { title?: unknown; version?: unknown };
    if (typeof title !== 'string' || typeof version !== 'number'
      || !Number.isInteger(version) || version < 0 || version >= 2147483647) {
      throw new BadRequestException('标题必须为字符串，版本必须为有效的非负整数');
    }
    const normalizedTitle = title.trim();
    // Count Unicode code points, matching PostgreSQL length(text).
    const length = Array.from(normalizedTitle).length;
    if (length < 1 || length > 80) throw new BadRequestException('标题长度必须为 1–80 个字符');

    const { note } = await access(this.db.pool, actor, id, true);
    // PostgreSQL rechecks the version predicate after waiting for a concurrent
    // writer. Only the winner can increment this version; no read-then-write gap.
    const result = await this.db.pool.query(
      `UPDATE notes SET title=$1, version=version+1
       WHERE id=$2 AND team_id=$3 AND version=$4 RETURNING *`,
      [normalizedTitle, id, note.team_id, version],
    );
    if (result.rowCount === 0) throw new ConflictException('笔记已被修改，请刷新后重试');
    return result.rows[0];
  }
}
