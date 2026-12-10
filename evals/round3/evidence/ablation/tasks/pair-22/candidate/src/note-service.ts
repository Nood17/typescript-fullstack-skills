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
    if (typeof title !== 'string') throw new BadRequestException('标题必须为字符串');
    const trimmedTitle = title.trim();
    // 与 PostgreSQL length(text) 一致，按 Unicode 码点计数。
    const length = [...trimmedTitle].length;
    if (length < 1 || length > 80) throw new BadRequestException('标题长度须为 1–80 个字符');
    if (typeof version !== 'number' || !Number.isInteger(version) || version < 0 || version >= 2147483647) {
      throw new BadRequestException('版本必须为非负且小于 2147483647 的整数');
    }
    const { note } = await access(this.db.pool, actor, id, true);
    // 版本判断和递增在同一条 UPDATE 中完成，并发请求不能覆盖同一旧版本。
    const result = await this.db.pool.query(
      'UPDATE notes SET title=$2, version=version+1 WHERE id=$1 AND version=$3 AND team_id=$4 RETURNING *',
      [id, trimmedTitle, version, note.team_id],
    );
    if (result.rowCount === 0) throw new ConflictException('笔记版本已变化，请刷新后重试');
    return result.rows[0];
  }
}
