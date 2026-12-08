import { BadRequestException, ForbiddenException, Inject, Injectable, NotFoundException } from '@nestjs/common';
import { TaskRepository } from './repository.js';

@Injectable()
export class TaskService {
  constructor(@Inject(TaskRepository) readonly repo: TaskRepository) {}

  async list(actor: string) { return this.repo.list(actor); }

  async create(actor: string, body: {workspaceId?: unknown; title?: unknown}) {
    if (typeof body.workspaceId !== 'string' || typeof body.title !== 'string' || !body.title.trim() || body.title.trim().length > 120) throw new BadRequestException();
    if (!await this.repo.membership(actor, body.workspaceId)) throw new ForbiddenException();
    return this.repo.create(body.workspaceId, body.title.trim());
  }

  async assign(actor: string, id: number, assignee: unknown) {
    if (!Number.isSafeInteger(id) || id < 1 || typeof assignee !== 'string' || !assignee.trim()) throw new BadRequestException();
    const task = await this.repo.get(id);
    if (!task) throw new NotFoundException();
    const member = await this.repo.membership(actor, task.workspace_id);
    if (!member) throw new NotFoundException();
    if (member.role !== 'admin') throw new ForbiddenException();
    if (!await this.repo.membership(assignee, task.workspace_id)) throw new BadRequestException();
    return this.repo.updateAssignee(id, assignee);
  }
}
