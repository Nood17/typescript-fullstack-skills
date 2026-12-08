import { Inject, Injectable } from '@nestjs/common';
import { Db } from './db.js';

export interface Task { id: number; workspace_id: string; title: string; assignee_id: string | null }

@Injectable()
export class TaskRepository {
  constructor(@Inject(Db) readonly db: Db) {}
  async get(id: number): Promise<Task | undefined> {
    return (await this.db.pool.query('SELECT * FROM tasks WHERE id=$1', [id])).rows[0];
  }
  async membership(user: string, workspace: string): Promise<{role: string} | undefined> {
    return (await this.db.pool.query('SELECT role FROM memberships WHERE user_id=$1 AND workspace_id=$2', [user, workspace])).rows[0];
  }
  async updateAssignee(id: number, assignee: string): Promise<Task> {
    return (await this.db.pool.query('UPDATE tasks SET assignee_id=$2 WHERE id=$1 RETURNING *', [id, assignee])).rows[0];
  }
  async list(user: string): Promise<Task[]> {
    return (await this.db.pool.query('SELECT t.* FROM tasks t JOIN memberships m ON m.workspace_id=t.workspace_id WHERE m.user_id=$1 ORDER BY t.id', [user])).rows;
  }
  async create(workspace: string, title: string): Promise<Task> {
    const client = await this.db.pool.connect();
    try {
      await client.query('BEGIN');
      const row = (await client.query('INSERT INTO tasks(workspace_id,title) VALUES($1,$2) RETURNING *', [workspace, title])).rows[0];
      await client.query('COMMIT');
      return row;
    } catch (error) {
      await client.query('ROLLBACK');
      throw error;
    } finally {
      client.release();
    }
  }
}
