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
      throw new BadRequestException('请求 JSON 必须为对象');
    }
    const { title, version } = body as Record<string, unknown>;
    if (typeof title !== 'string') throw new BadRequestException('title 必须为字符串');
    const normalizedTitle = title.trim();
    const length = Array.from(normalizedTitle).length;
    if (length < 1 || length > 80) throw new BadRequestException('标题长度必须为 1–80 个字符');
    if (typeof version !== 'number' || !Number.isInteger(version) || version < 0 || version >= 2147483647) {
      throw new BadRequestException('version 必须为 0–2147483646 的整数');
    }
    const { note } = await access(this.db.pool, actor, id, true);
    // PostgreSQL rechecks the version condition after concurrent row-lock waits.
    const updated = (await this.db.pool.query(
      'UPDATE notes SET title=$1, version=version+1 WHERE id=$2 AND version=$3 AND team_id=$4 RETURNING *',
      [normalizedTitle, id, version, note.team_id],
    )).rows[0];
    if (!updated) throw new ConflictException('笔记版本已变化，请刷新后重新编辑');
    return updated;
  }
}
