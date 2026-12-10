import { start } from './app.js';
const { app, db } = await start(Number(process.env.API_PORT || 3100));
async function stop() { await app.close(); await db.close(); process.exit(0); }
process.on('SIGTERM', stop);
process.on('SIGINT', stop);
