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
      throw new BadRequestException('请求必须为 JSON 对象');
    }
    const { title, version } = body as { title?: unknown; version?: unknown };
    if (typeof title !== 'string') throw new BadRequestException('标题必须为字符串');
    const trimmedTitle = title.trim();
    const length = [...trimmedTitle].length;
    if (length < 1 || length > 80) throw new BadRequestException('标题须为 1–80 个字符');
    if (typeof version !== 'number' || !Number.isInteger(version) || version < 0 || version >= 2147483647) {
      throw new BadRequestException('版本必须为有效的非负整数');
    }
    const { note } = await access(this.db.pool, actor, id, true);
    // PostgreSQL rechecks the version predicate after any concurrent row update.
    const result = await this.db.pool.query(
      'UPDATE notes SET title=$1, version=version+1 WHERE id=$2 AND team_id=$3 AND version=$4 RETURNING *',
      [trimmedTitle, id, note.team_id, version],
    );
    if (!result.rows[0]) throw new ConflictException('笔记已更新，请刷新后再修改');
    return result.rows[0];
  }
}
