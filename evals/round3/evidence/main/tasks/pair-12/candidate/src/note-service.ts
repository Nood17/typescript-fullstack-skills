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
    if (typeof body !== 'object' || body === null || Array.isArray(body)) {
      throw new BadRequestException('请求必须为 JSON 对象');
    }
    const { title, version } = body as Record<string, unknown>;
    if (typeof title !== 'string' || typeof version !== 'number' ||
        !Number.isInteger(version) || version < 0 || version >= 2147483647) {
      throw new BadRequestException('标题或版本无效');
    }
    const normalizedTitle = title.trim();
    const length = Array.from(normalizedTitle).length;
    if (length < 1 || length > 80) throw new BadRequestException('标题长度须为 1–80 个字符');

    const { note } = await access(this.db.pool, actor, id, true);
    // PostgreSQL rechecks the version predicate after any concurrent writer commits.
    const result = await this.db.pool.query(
      'UPDATE notes SET title=$1, version=version+1 WHERE id=$2 AND team_id=$3 AND version=$4 RETURNING *',
      [normalizedTitle, id, note.team_id, version],
    );
    if (!result.rows.length) throw new ConflictException('笔记已更新，请刷新后确认修改');
    return result.rows[0];
  }
}
