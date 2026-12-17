// The autoloader builds a single standalone index.html page carrying
// payloads/autoloader.js as the homescreen orchestrator. At runtime:
//   1. It probes if the process is already jailbroken (uid 0).
//   2. If exploitation is needed, it selects Wobkot Relapse.
//   3. It dynamically executes the selected exploit via api.executePayload().
//   4. The embedded kstuff launcher is already running; no socket is opened.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

/* ---- autoloader orchestrator: payloads/autoloader.js ----------------------- */

const autoloaderSrc = fs.readFileSync('payloads/autoloader.js', 'utf8');

function testSelectExploit(options) {
  const sandbox = {
    URLSearchParams,
    location: { search: options.search || '' },
    navigator: {
      userAgent: options.fw ? 'PlayStation 5/' + options.fw : (options.ua !== undefined ? options.ua : 'Mozilla/5.0'),
      onLine: options.onLine !== undefined ? options.onLine : true,
    },
  };
  vm.createContext(sandbox);
  const code = `(function() {
    ${autoloaderSrc.replace('return async function', 'return selectExploit; return async function')}
  })()(${JSON.stringify(options.api || {})})`;
  return vm.runInContext(code, sandbox);
}

(async () => {
  // Wobkot Relapse is the only packaged exploit, online or offline.
  for (const fw of ['3.00', '3.10', '3.20', '4.00', '4.02', '4.03', '4.50', '4.51',
                    '5.00', '5.02', '5.10', '5.50', '6.00', '6.72', '7.00', '7.61',
                    '8.60', '9.00', '9.05', '9.60', '10.01', '11.00', '11.40',
                    '12.00', '12.02', '12.70', '13.00', '13.60']) {
    for (const onLine of [true, false]) {
      const choice = testSelectExploit({ fw, onLine });
      assert(choice.file.endsWith('relapse.js'), fw + ' must choose Wobkot Relapse');
      assert.deepEqual([...choice.args], []);
    }
  }

  // Desktop query parameters follow the same rule.
  const desk905 = testSelectExploit({ ua: 'Mozilla/5.0', search: '?fw=9.05', onLine: true });
  assert(desk905.file.endsWith('relapse.js'));
  assert.deepEqual([...desk905.args], []);
  const desk905Offline = testSelectExploit({
    ua: 'Mozilla/5.0', search: '?fw=9.05', onLine: false,
  });
  assert(desk905Offline.file.endsWith('relapse.js'));

  const desk1300 = testSelectExploit({ ua: 'Mozilla/5.0', search: '?fw=13.00', onLine: false });
  assert(desk1300.file.endsWith('relapse.js'));
  assert.deepEqual([...desk1300.args], []);

  // Test the orchestrator execution flow in payloads/autoloader.js
  const AsyncFunction = (async function () {}).constructor;
  const runner = new AsyncFunction('api', autoloaderSrc);

  function makeMockApi(options = {}) {
    const executed = [];
    const logs = [];
    return {
      executed,
      logs,
      log: async (msg, type) => { logs.push({ msg, type }); },
      chain: {
        syscall: async (nr) => {
          if (nr === 24) return { low: options.jailbroken ? 0 : 1000, hi: 0 };
          throw new Error('Unexpected syscall: ' + nr);
        },
      },
      executePayload: async (code, payloadArgs) => {
        executed.push({ code, payloadArgs });
        return { failed: !!options.exploitFails && executed.length === 1 };
      },
    };
  }

  // Flow A: Process is already root / jailbroken -> skips the exploit and closes browser.
  {
    const api = makeMockApi({ jailbroken: true });
    let closed = 0;
    const oldWindow = globalThis.window;
    globalThis.window = { WKAL_CLOSE_BROWSER: () => { closed++; } };
    try {
      const run = await runner(api);
      if (typeof run === 'function') await run(api);
      assert.equal(api.executed.length, 0, 'Must not execute any payload if already jailbroken');
      assert(api.logs.some(l => l.msg.includes('Process is already jailbroken')));
      assert.equal(closed, 1, 'Must request closing the browser when already jailbroken');
    } finally {
      if (oldWindow === undefined) delete globalThis.window;
      else globalThis.window = oldWindow;
    }
  }

  // Flow B: homescreen page -> one Relapse execution, no socket or autoload.
  for (const selection of [
    { fw: '11.00', onLine: true },
    { fw: '11.00', onLine: false },
    { fw: '9.05', onLine: true },
    { fw: '9.05', onLine: false },
  ]) {
    const api = makeMockApi();
    const originalFetch = globalThis.fetch;
    const fetched = [];
    globalThis.fetch = async url => {
      fetched.push(String(url));
      return { ok: true, text: async () => '// code for ' + url };
    };
    const oldUA = globalThis.navigator;
    const oldLocation = globalThis.location;
    try {
      Object.defineProperty(globalThis, 'navigator', {
        value: { userAgent: 'PlayStation 5/' + selection.fw, onLine: selection.onLine },
        configurable: true,
      });
      globalThis.location = { search: '' };
      const run = await runner(api);
      if (typeof run === 'function') await run(api);
      assert.equal(api.executed.length, 1, 'Homescreen mode must execute exactly one exploit');
      assert.match(api.executed[0].code, /relapse\.js/);
      assert.deepEqual(api.executed[0].payloadArgs, []);
      assert(api.logs.some(l => l.msg.includes('kstuff-ng launcher embedded')));
      assert(!fetched.some(url => url.includes('autoload.js')),
        'Homescreen mode must not fetch autoload.js');
    } finally {
      globalThis.fetch = originalFetch;
      if (oldUA === undefined) delete globalThis.navigator;
      else Object.defineProperty(globalThis, 'navigator', {
        value: oldUA, configurable: true,
      });
      if (oldLocation === undefined) delete globalThis.location;
      else globalThis.location = oldLocation;
    }
  }

  // Custom profile page config updates log labels and triggers browser auto-close.
  {
    const api = makeMockApi();
    const originalFetch = globalThis.fetch;
    const oldWindow = globalThis.window;
    let closed = 0;
    globalThis.fetch = async url => ({ ok: true, text: async () => '// code for ' + url });
    globalThis.window = {
      WKAL_PAGE: { appName: 'FTP Server', payloadName: 'ftpsrv' },
      WKAL_CLOSE_BROWSER: () => { closed++; },
    };
    try {
      const run = await runner(api);
      if (typeof run === 'function') await run(api);
      assert(api.logs.some(l => l.msg.includes('FTP Server initialized')));
      assert(api.logs.some(l => l.msg.includes('ftpsrv launcher embedded')));
      assert.equal(closed, 1, 'Must request closing the browser on completion');
    } finally {
      globalThis.fetch = originalFetch;
      if (oldWindow === undefined) delete globalThis.window;
      else globalThis.window = oldWindow;
    }
  }

  // A failed kernel exploit must not run anything else or close the browser.
  {
    const api = makeMockApi({ exploitFails: true });
    const originalFetch = globalThis.fetch;
    const oldWindow = globalThis.window;
    let closed = 0;
    globalThis.fetch = async url => ({ ok: true, text: async () => '// code for ' + url });
    globalThis.window = { WKAL_CLOSE_BROWSER: () => { closed++; } };
    try {
      const run = await runner(api);
      if (typeof run === 'function') await assert.rejects(run(api), /failed; refusing/);
      assert.equal(api.executed.length, 1);
      assert.match(api.executed[0].code, /relapse\.js/);
      assert.equal(closed, 0, 'Must not close browser if exploit failed');
    } finally {
      globalThis.fetch = originalFetch;
      if (oldWindow === undefined) delete globalThis.window;
      else globalThis.window = oldWindow;
    }
  }

  // Modular AppCache build architecture:
  const makefile = fs.readFileSync('Makefile', 'utf8');
  assert(makefile.includes('build/autoloader'),
    'Makefile must stage the modular autoloader');
  assert(!makefile.includes('build/autoloader/$$chain.html'),
    'Makefile should not build separate chain pages');

  // Generated frontend/dist may belong to an older build. The modular staging
  // test constructs a clean tree and verifies the staged Wobkot/Relapse assets.

  // The server holds no selection state and gates manifest per request:
  const httpServer = fs.readFileSync('src/http_server.c', 'utf8');
  for (const gone of ['selected_exploit', 'active_exploit', '# selected exploit']) {
    assert(!httpServer.includes(gone), 'src/http_server.c still references ' + gone);
  }
  assert(!/^static atomic_int .*exploit/m.test(httpServer),
    'the server must not keep a remembered choice');
  for (const present of [
    'static int firmware_supported(struct MHD_Connection *conn) {',
    'return fw >= 3.00f && fw <= 13.60f;',
    'int cache_allowed = firmware_supported(conn);',
    'if (entry_page && !cache_allowed) {',
  ]) {
    assert(httpServer.includes(present),
      'src/http_server.c should still gate the manifest per request: ' + present);
  }

  console.log('Selection flow passed: Wobkot Relapse dispatch, ' +
    'embedded kstuff launcher, and one modular index page.');
})().catch(error => { console.error(error); process.exitCode = 1; });
