import { BadRequestException, ForbiddenException, NotFoundException } from '@nestjs/common';
import type pg from 'pg';

export function noteId(value: string): number {
  if (!/^\d+$/.test(value)) throw new BadRequestException();
  const id = Number(value);
  if (!Number.isInteger(id) || id < 1 || id > 2147483647) throw new BadRequestException();
  return id;
}

export async function access(pool: pg.Pool, actor: string, id: number, write = false) {
  const note = (await pool.query('SELECT * FROM notes WHERE id=$1', [id])).rows[0];
  if (!note) throw new NotFoundException();
  const member = (await pool.query('SELECT role FROM memberships WHERE team_id=$1 AND actor_id=$2', [note.team_id, actor])).rows[0];
  if (!member) throw new NotFoundException();
  if (write && member.role === 'viewer') throw new ForbiddenException();
  return { note, member };
}
