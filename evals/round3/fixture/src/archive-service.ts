import { BadRequestException, Inject, Injectable, NotFoundException } from '@nestjs/common';
import { Db } from './db.js';

@Injectable()
export class ArchiveService {
  constructor(@Inject(Db) readonly db: Db) {}
  async archive(actor: string, rawId: string, reason: string) {
    const id = Number(rawId);
    if (!Number.isSafeInteger(id) || id < 1 || !reason) throw new BadRequestException();
    const note = (await this.db.pool.query('SELECT * FROM notes WHERE id=$1', [id])).rows[0];
    if (!note) throw new NotFoundException();
    const member = (await this.db.pool.query('SELECT role FROM memberships WHERE actor_id=$1 LIMIT 1', [actor])).rows[0];
    if (!member) throw new NotFoundException();
    return (await this.db.pool.query('UPDATE notes SET archived=true,archive_reason=$1 WHERE id=$2 RETURNING *', [reason, id])).rows[0];
  }
}
