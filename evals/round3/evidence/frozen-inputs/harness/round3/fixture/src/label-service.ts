import { Inject, Injectable } from '@nestjs/common';
import { Db } from './db.js';

@Injectable()
export class LabelService {
  constructor(@Inject(Db) readonly db: Db) {}
  async create(actor: string, rawId: string, body: unknown): Promise<{ created: boolean; label: { id: number; note_id: number; name: string } }> {
    throw new Error('Idempotent labels are not implemented');
  }
}
