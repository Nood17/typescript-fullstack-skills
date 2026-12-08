import 'reflect-metadata';
import { Body, Controller, Get, Headers, Inject, Module, Param, Patch, Post, UnauthorizedException } from '@nestjs/common';
import { NestFactory } from '@nestjs/core';
import { Db } from './db.js';
import { TaskRepository } from './repository.js';
import { TaskService } from './service.js';

function actor(value: string | undefined): string {
  if (!value) throw new UnauthorizedException();
  return value;
}

@Controller()
class TasksController {
  constructor(@Inject(TaskService) readonly service: TaskService) {}
  @Get('health') health() { return {ok: true}; }
  @Get('tasks') list(@Headers('x-user-id') user: string | undefined) { return this.service.list(actor(user)); }
  @Post('tasks') create(@Headers('x-user-id') user: string | undefined, @Body() body: {workspaceId?: unknown; title?: unknown}) {
    return this.service.create(actor(user), body);
  }
  @Patch('tasks/:id/assignee') assign(@Headers('x-user-id') user: string | undefined, @Param('id') id: string, @Body() body: {assigneeId?: unknown}) {
    return this.service.assign(actor(user), Number(id), body.assigneeId);
  }
}

@Module({controllers: [TasksController], providers: [Db, TaskRepository, TaskService]})
class AppModule {}

export async function start(port: number) {
  const app = await NestFactory.create(AppModule, {logger: false});
  await app.listen(port, '127.0.0.1');
  return {app, db: app.get(Db)};
}
