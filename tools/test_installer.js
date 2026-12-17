// Exercise cache completion, failures, repair and the pointer without a PS5.
//
// The installer automatically caches the Wobkot page on supported firmwares.
// When the cache completes, the homescreen shortcut is installed and the pointer
// routes to the single modular page.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const FW = ['3.00', '3.10', '3.20', '4.00', '4.02', '4.03', '4.50', '4.51',
  '5.00', '5.02', '5.10', '5.50', '6.00', '6.72', '7.00', '7.61', '8.60', '9.00', '9.05', '9.60',
  '10.01', '11.00', '11.40', '12.00', '12.02', '12.70', '13.00', '13.60'];

function setup(file, options = {}) {
  const html = fs.readFileSync(file, 'utf8');
  const appName = options.appName || 'kstuff-ng';
  const code = html.match(/<script>([\s\S]*?)<\/script>/)[1]
    .replaceAll('[[VERSION_PLACEHOLDER]]', 'test-version')
    .replaceAll('[[APP_NAME_PLACEHOLDER]]', appName)
    .replaceAll('[[APP_NAME_JSON]]', JSON.stringify(appName));
  const nodes = Object.fromEntries(['status', 'repair', 'progress', 'percent', 'detail', 'progressBar',
    'cacheCorruptOverlay', 'cancelRepair', 'repairMessage']
    .map(key => [key, { hidden: true, className: '', textContent: '', style: {}, focus() {},
      setAttribute(key, value) { this[key] = String(value); },
      removeAttribute(key) { delete this[key]; } }]));
  // Seed the text the markup starts with, so a handler that writes nothing is
  // distinguishable from one that writes the expected message.
  nodes.status.textContent = 'Caching content...';
  nodes.progress.hidden = false;
  nodes.percent.hidden = false;
  nodes.progress['aria-valuenow'] = '0';
  const requests = [];
  const requestOptions = [];
  const listeners = {};
  let swaps = 0;
  let target;
  const sandbox = {
    URLSearchParams,
    document: { getElementById: key => nodes[key] },
    navigator: {
      userAgent: options.fw ? 'PlayStation 5/' + options.fw : (options.ua !== undefined ? options.ua : 'Mozilla/5.0'),
      onLine: options.onLine !== undefined ? options.onLine : true,
    },
    location: {
      search: options.search || '', pathname: '/', replace: path => { target = path; },
    },
    confirm: () => !!options.confirm,
    setTimeout: () => {},
    fetch: async (path, init) => {
      requests.push(path);
      requestOptions.push(init || {});
      if (path.endsWith('__complete__')) return { text: async () => options.incomplete ? 'wrong' : 'test-version' };
      return { ok: !options.requestFails };
    },
    applicationCache: options.noCache ? undefined : {
      // Real AppCache states. A re-run over an existing cache fires updateready
      // without necessarily leaving the cache in UPDATEREADY, and swapCache()
      // then throws InvalidStateError.
      UNCACHED: 0, CHECKING: 1, DOWNLOADING: 2, UPDATEREADY: 4, CACHED: 5, OBSOLETE: 3,
      status: options.status === undefined ? 4 : options.status,
      addEventListener: (event, fn) => { listeners[event] = fn; },
      swapCache() {
        if (this.status !== this.UPDATEREADY) {
          const error = new Error('The object is in an invalid state');
          error.name = 'InvalidStateError';
          throw error;
        }
        swaps++;
        this.status = this.CACHED;
      },
    },
  };
  sandbox.window = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(code, sandbox);
  return { nodes, requests, requestOptions, listeners, swaps: () => swaps, target: () => target };
}

const flush = () => new Promise(resolve => setImmediate(resolve));

function assertAction(test, path) {
  const index = test.requests.indexOf(path);
  assert(index >= 0, 'expected request ' + path);
  const init = test.requestOptions[index] || {};
  assert.equal(init.method, 'POST', path + ' must use POST');
  assert.equal(init.headers && init.headers['X-WKALI-Request'], '1',
    path + ' must carry the action marker');
}

const runInstaller = options => setup('frontend/installer-page/index.html',
  { fw: '11.00', ...options });

(async () => {
  // Cache completion is enough to install automatically.
  for (const event of ['cached', 'noupdate', 'updateready']) {
    for (const status of [4, 5]) {
      const test = runInstaller({ status });
      test.listeners[event]();
      test.listeners[event]();
      await flush();
      assert.deepEqual(test.requests, ['/app/test-version/__complete__', '/install'],
        event + ' at status ' + status + ': should install');
      assertAction(test, '/install');
      assert.equal(test.swaps(), event === 'updateready' && status === 4 ? 1 : 0,
        event + ' at status ' + status + ': unexpected number of swaps');
      assert.match(test.nodes.status.textContent, /Installed/);
      assert.match(test.nodes.detail.textContent, /open kstuff-ng from the homescreen/);
      assert.equal(test.nodes.status.className, 'success');
      assert.equal(test.nodes.progress.className, 'success');
      test.listeners.cached();
      assert.equal(test.nodes.progress.className, 'success', 'late cache events must preserve success');
    }
  }

  // Supported firmware starts caching on bare load without user interaction.
  for (const fw of FW) {
    const bare = runInstaller({ fw });
    assert.equal(typeof bare.listeners.cached, 'function', fw + ' must start caching');
    assert.equal(bare.nodes.progress.hidden, false, fw + ' must show progress');
    assert.deepEqual(bare.requests, [], fw + ' must wait for the cache to complete');
  }

  // Unsupported firmware exits before starting the cache, including desktop preview.
  for (const options of [{ fw: '2.50' }, { fw: '14.00' }, { fw: null, search: '?fw=2.50' }]) {
    const unsupported = runInstaller(options);
    assert.match(unsupported.nodes.status.textContent, /Unsupported/);
    assert.deepEqual(Object.keys(unsupported.listeners), []);
    assertAction(unsupported, '/exit');
  }

  // Progress reaches 100% only once the cache is complete.
  const meter = runInstaller();
  meter.listeners.progress({ loaded: 1, total: 4 });
  assert.equal(meter.nodes.progress['aria-valuenow'], '25');
  assert.equal(meter.nodes.progressBar.style.transform, 'scaleX(0.25)');
  assert.equal(meter.nodes.percent.textContent, '25%');
  meter.listeners.progress({ loaded: 4, total: 4 });
  assert.equal(meter.nodes.progress['aria-valuenow'], '99', '100% requires completed cache');
  meter.listeners.progress({ loaded: 1, total: 0 });
  assert.equal(meter.nodes.progress['aria-valuenow'], undefined);
  assert.equal(meter.nodes.progress.className, 'indeterminate');
  meter.listeners.cached();
  await flush();
  assert.equal(meter.nodes.progress['aria-valuenow'], '100');
  assert.equal(meter.nodes.progressBar.style.transform, 'scaleX(1)');
  assert.equal(meter.nodes.progress.className, 'success');
  assert.equal(meter.nodes.percent.textContent, '100%');

  // A bad marker or failed installation offers repair.
  for (const options of [{ incomplete: true }, { requestFails: true }]) {
    const test = runInstaller(options);
    test.listeners.downloading();
    test.listeners.cached();
    await flush();
    assert.equal(test.nodes.repair.hidden, false);
    if (options.incomplete) {
      assert(!test.requests.includes('/install'));
    } else {
      assertAction(test, '/install');
    }
  }

  // An error during a download is corruption; one during the check is not, and
  // neither may be silent.
  const during = runInstaller();
  during.listeners.downloading();
  during.listeners.error();
  assert.equal(during.nodes.repair.hidden, false, 'a download failure must offer repair');
  assert.equal(during.nodes.cacheCorruptOverlay.hidden, false);
  assert.equal(during.nodes.status.className, 'error');
  during.nodes.cancelRepair.onclick();
  assert.equal(during.nodes.cacheCorruptOverlay.hidden, true);
  assert.deepEqual(during.requests, [], 'dismissing repair must not clear browser data');

  for (const event of ['error', 'obsolete']) {
    for (const phase of ['before', 'after']) {
      const quiet = runInstaller();
      if (phase === 'after') {
        quiet.listeners.downloading();
        quiet.listeners.cached();
        await flush();
        assert.match(quiet.nodes.status.textContent, /Installed/);
      }
      quiet.listeners[event]();
      await flush();
      assert.equal(quiet.nodes.repair.hidden, true,
        event + ' ' + phase + ' download must not offer WebKit-data repair');
      assert.equal(quiet.nodes.cacheCorruptOverlay.hidden, true);
      const expected = phase === 'after' ? /Installed/
        : event === 'obsolete' ? /superseded/
        : /could not be checked/;
      assert.match(quiet.nodes.status.textContent, expected,
        event + ' ' + phase + ' left the status as: ' + quiet.nodes.status.textContent);
    }
  }

  // Repair is offered but does nothing until confirmed.
  const silent = runInstaller();
  silent.listeners.error();
  silent.nodes.repair.onclick();
  await flush();
  assert.equal(silent.requests.length, 0, 'Repair requires confirmation');

  const repair = runInstaller({ confirm: true });
  repair.listeners.downloading();
  repair.listeners.error();
  repair.nodes.repair.onclick();
  await flush();
  assert.deepEqual(repair.requests, ['/clear-webkit-data']);
  assertAction(repair, '/clear-webkit-data');
  assert.match(repair.nodes.status.textContent, /cleared/);

  // Without AppCache the page displays an error and makes no requests.
  const absent = runInstaller({ noCache: true });
  assert.equal(absent.requests.length, 0);
  assert.match(absent.nodes.status.textContent, /does not support/);

  // The pointer redirects on a complete cache, both online and offline.
  for (const options of [{}, { onLine: false }, { incomplete: true }]) {
    const pointer = setup('frontend/pointer/index.html', { fw: '11.00', ...options });
    await flush();
    assert.equal(pointer.target(), options.incomplete ? undefined : '/app/test-version/index.html');
    if (options.incomplete) assert.match(pointer.nodes.status.textContent, /incomplete/);
  }

  for (const options of [{ fw: '2.50' }, { fw: '14.00' }, { search: '?fw=2.50' }]) {
    const unsupported = setup('frontend/pointer/index.html', options);
    await flush();
    assert.equal(unsupported.target(), undefined);
    assert.match(unsupported.nodes.status.textContent, /Unsupported/);
  }

  // Desktop preview testing via ?fw= query parameter:
  const pDesk = setup('frontend/pointer/index.html', { ua: 'Mozilla/5.0', search: '?fw=11.00' });
  await flush();
  assert.equal(pDesk.target(), '/app/test-version/index.html?fw=11.00', '?fw=11.00 desktop preserves fw parameter');

  console.log('Installer checks passed: cache events, marker, automatic caching, errors, repair and pointer.');
})().catch(error => { console.error(error); process.exitCode = 1; });
