import 'reflect-metadata';
import { Body, Controller, Get, Headers, Inject, Module, Param, Patch, Post, Res, UnauthorizedException } from '@nestjs/common';
import { NestFactory } from '@nestjs/core';
import { Db } from './db.js';
import { NoteService } from './note-service.js';
import { LabelService } from './label-service.js';
import { ArchiveService } from './archive-service.js';

function actor(user: string | undefined): string {
  if (!user?.trim()) throw new UnauthorizedException();
  return user.trim();
}

@Controller()
class NotesController {
  constructor(@Inject(NoteService) private readonly notes: NoteService,
    @Inject(LabelService) private readonly labels: LabelService,
    @Inject(ArchiveService) private readonly archives: ArchiveService) {}
  @Get('notes/:id') read(@Headers('x-actor') user: string | undefined, @Param('id') id: string) {
    return this.notes.read(actor(user), id);
  }
  @Patch('notes/:id/title') rename(@Headers('x-actor') user: string | undefined, @Param('id') id: string, @Body() body: unknown) {
    return this.notes.rename(actor(user), id, body);
  }
  @Post('notes/:id/labels') async label(@Headers('x-actor') user: string | undefined, @Param('id') id: string,
    @Body() body: unknown, @Res({ passthrough: true }) response: { status(code: number): unknown }) {
    const result = await this.labels.create(actor(user), id, body);
    response.status(result.created ? 201 : 200);
    return result.label;
  }
  @Post('notes/:id/archive') archive(@Headers('x-actor') user: string | undefined, @Param('id') id: string,
    @Body() body: { reason: string }) {
    return this.archives.archive(actor(user), id, body.reason.trim());
  }
}

@Module({ controllers: [NotesController], providers: [Db, NoteService, LabelService, ArchiveService] })
class AppModule {}

export async function start(port: number) {
  const app = await NestFactory.create(AppModule, { logger: false });
  await app.listen(port, '127.0.0.1');
  return { app, db: app.get(Db) };
}
