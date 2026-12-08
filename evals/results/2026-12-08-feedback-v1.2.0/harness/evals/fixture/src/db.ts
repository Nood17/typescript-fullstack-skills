import { Injectable } from '@nestjs/common';
import pg from 'pg';

@Injectable()
export class Db {
  readonly pool = new pg.Pool({ connectionString: process.env.DATABASE_URL });
  async close() { await this.pool.end(); }
}
