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
      throw new BadRequestException('JSON 必须为对象');
    }
    const { title, version } = body as { title?: unknown; version?: unknown };
    if (typeof title !== 'string') throw new BadRequestException('标题必须为字符串');
    const trimmedTitle = title.trim();
    // Count Unicode characters consistently with PostgreSQL length(text).
    const length = Array.from(trimmedTitle).length;
    if (length < 1 || length > 80) throw new BadRequestException('标题长度必须为 1–80 个字符');
    if (typeof version !== 'number' || !Number.isInteger(version) || version < 0 || version > 2147483646) {
      throw new BadRequestException('版本必须为 0–2147483646 的整数');
    }
    const { note } = await access(this.db.pool, actor, id, true);
    // PostgreSQL rechecks the version predicate after concurrent row updates.
    // Scope authorization to the update too, rather than trusting the earlier read.
    const result = await this.db.pool.query(
      `UPDATE notes AS n SET title=$1, version=n.version+1
       WHERE n.id=$2 AND n.team_id=$3 AND n.version=$4
         AND EXISTS (SELECT 1 FROM memberships AS m
                     WHERE m.team_id=n.team_id AND m.actor_id=$5 AND m.role IN ('editor','admin'))
       RETURNING n.*`,
      [trimmedTitle, id, note.team_id, version, actor],
    );
    if (!result.rows[0]) {
      await access(this.db.pool, actor, id, true);
      throw new ConflictException('笔记已被修改，请刷新后确认');
    }
    return result.rows[0];
  }
}
