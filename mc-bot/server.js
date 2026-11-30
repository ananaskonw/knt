const http = require('http');
const mineflayer = require('mineflayer');
const { pathfinder, Movements, goals } = require('mineflayer-pathfinder');
const pvp = require('mineflayer-pvp').plugin;
const Vec3 = require('vec3');

const HOST = 'privatetest.aternos.me';
const PORT = 25565;
const USERNAME = 'Gemini_Hydrogen';
const VERSION = '1.20.1';

let bot = null;
let mcData = null;
const eventLog = [];
function logEvent(type, msg) {
  const entry = { t: new Date().toISOString(), type, msg };
  eventLog.push(entry);
  if (eventLog.length > 100) eventLog.shift();
  console.log(`[${type}] ${msg}`);
}

function createBot() {
  bot = mineflayer.createBot({
    host: HOST,
    port: PORT,
    username: USERNAME,
    version: VERSION,
    auth: 'offline',
    hideErrors: false
  });

  bot.loadPlugin(pathfinder);
  bot.loadPlugin(pvp);

  bot.once('spawn', () => {
    mcData = require('minecraft-data')(bot.version);
    const defaultMove = new Movements(bot);
    defaultMove.canDig = true;
    defaultMove.allow1by1towers = true;
    bot.pathfinder.setMovements(defaultMove);
    logEvent('spawn', `Spawned at ${bot.entity.position.toString()} in ${bot.game.dimension}`);
  });

  bot.on('chat', (username, message) => {
    if (username === bot.username) return;
    logEvent('chat', `<${username}> ${message}`);
  });

  bot.on('message', (jsonMsg) => {
    const text = jsonMsg.toString();
    if (text && !text.startsWith('<')) {
      logEvent('system', text);
    }
  });

  bot.on('death', () => {
    logEvent('death', `Died at ${bot.entity ? bot.entity.position.toString() : 'unknown'}`);
  });

  bot.on('kicked', (reason) => {
    logEvent('kicked', JSON.stringify(reason));
  });

  bot.on('error', (err) => {
    logEvent('error', err.message || String(err));
  });

  bot.on('end', (reason) => {
    logEvent('end', `Disconnected: ${reason}`);
    setTimeout(createBot, 5000);
  });
}

createBot();

function getStatus() {
  if (!bot || !bot.entity) {
    return { connected: false, events: eventLog.slice(-20) };
  }
  const pos = bot.entity.position;
  const inv = bot.inventory.items().map(i => ({ name: i.name, count: i.count, slot: i.slot }));
  const players = Object.values(bot.players)
    .filter(p => p.username !== bot.username)
    .map(p => ({
      username: p.username,
      pos: p.entity ? p.entity.position : null,
      dist: p.entity ? Math.round(p.entity.position.distanceTo(pos)) : null
    }));
  const entities = Object.values(bot.entities)
    .filter(e => e !== bot.entity && e.position.distanceTo(pos) < 32)
    .map(e => ({
      name: e.name || e.displayName || e.type,
      type: e.type,
      dist: Math.round(e.position.distanceTo(pos)),
      pos: e.position
    }))
    .sort((a, b) => a.dist - b.dist)
    .slice(0, 15);

  return {
    connected: true,
    username: bot.username,
    dimension: bot.game.dimension,
    gameMode: bot.game.gameMode,
    health: bot.health,
    food: bot.food,
    pos: { x: Math.round(pos.x * 10) / 10, y: Math.round(pos.y * 10) / 10, z: Math.round(pos.z * 10) / 10 },
    inventory: inv,
    players,
    nearbyEntities: entities,
    events: eventLog.slice(-20)
  };
}

const server = http.createServer(async (req, res) => {
  res.setHeader('Content-Type', 'application/json');
  if (req.method === 'GET' && req.url === '/status') {
    res.end(JSON.stringify(getStatus(), null, 2));
    return;
  }
  if (req.method === 'POST' && (req.url === '/eval' || req.url === '/mcp')) {
    let body = '';
    req.on('data', chunk => body += chunk);
    req.on('end', async () => {
      try {
        const data = JSON.parse(body || '{}');
        const code = data.code || (data.params && data.params.arguments && data.params.arguments.code);
        if (!code) {
          res.statusCode = 400;
          res.end(JSON.stringify({ error: 'Missing code' }));
          return;
        }
        const fn = new Function('bot', 'mcData', 'pathfinder', 'Movements', 'goals', 'Vec3', `return (async () => { ${code} })();`);
        const result = await fn(bot, mcData, pathfinder, Movements, goals, Vec3);
        res.end(JSON.stringify({ ok: true, result: result === undefined ? null : result }, null, 2));
      } catch (err) {
        res.statusCode = 500;
        res.end(JSON.stringify({ ok: false, error: err.message, stack: err.stack }));
      }
    });
    return;
  }
  res.statusCode = 404;
  res.end(JSON.stringify({ error: 'Not found' }));
});

server.listen(3000, '127.0.0.1', () => {
  console.log('Bot control server listening on http://127.0.0.1:3000');
});
