// Exercise cache completion, failures, unsupported firmwares, auto-close, and
// the pointer without a PS5.
//
// Both the installer page and the pointer stay visually blank (no visible logs
// or UI elements). When the cache completes, the homescreen shortcut is
// installed and the browser is closed; on subsequent launches the pointer
// routes directly to the modular page.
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
  const nodes = { status: { hidden: true, textContent: '' } };
  const requests = [];
  const requestOptions = [];
  const listeners = {};
  let swaps = 0;
  let closed = 0;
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
    setTimeout: () => {},
    close: () => { closed++; },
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
  return { nodes, requests, requestOptions, listeners, swaps: () => swaps, closed: () => closed, target: () => target };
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
  // Installer page must render no visible UI elements.
  const installerHtml = fs.readFileSync('frontend/installer-page/index.html', 'utf8');
  for (const forbidden of ['<main', '<h1', '<footer', 'logo.svg', 'progressBar', 'cacheCorruptOverlay']) {
    assert(!installerHtml.includes(forbidden), 'installer page must not contain visible UI: ' + forbidden);
  }

  // Cache completion is enough to install automatically and request closing the browser.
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
      assert.equal(test.closed(), 1, 'installer should request closing the browser after install');
      // Late cache events must be ignored after completion.
      test.listeners.cached();
      await flush();
      assert.equal(test.requests.length, 2, 'late cache events must not re-trigger /install');
    }
  }

  // Supported firmware starts caching on bare load without user interaction.
  for (const fw of FW) {
    const bare = runInstaller({ fw });
    assert.equal(typeof bare.listeners.cached, 'function', fw + ' must start caching');
    assert.deepEqual(bare.requests, [], fw + ' must wait for the cache to complete');
  }

  // Unsupported firmware exits before starting the cache, including desktop preview.
  for (const options of [{ fw: '2.50' }, { fw: '14.00' }, { fw: null, search: '?fw=2.50' }]) {
    const unsupported = runInstaller(options);
    assert.deepEqual(Object.keys(unsupported.listeners), []);
    assertAction(unsupported, '/exit');
    assert.equal(unsupported.closed(), 1, 'unsupported firmware should request closing the browser');
  }

  // A bad marker must not call /install or close the browser.
  {
    const test = runInstaller({ incomplete: true });
    test.listeners.cached();
    await flush();
    assert(!test.requests.includes('/install'), 'incomplete cache must not trigger /install');
    assert.equal(test.closed(), 0, 'incomplete cache must not close the browser');
  }

  // A failed /install request must not close the browser.
  {
    const test = runInstaller({ requestFails: true });
    test.listeners.cached();
    await flush();
    assertAction(test, '/install');
    assert.equal(test.closed(), 0, 'failed /install must not close the browser');
  }

  // Cache error or obsolete event blocks subsequent /install attempts.
  for (const event of ['error', 'obsolete']) {
    const test = runInstaller();
    test.listeners[event]();
    test.listeners.cached();
    await flush();
    assert.deepEqual(test.requests, [], event + ' must block /install');
    assert.equal(test.closed(), 0, event + ' must not close the browser');
  }

  // Without AppCache the page makes no requests.
  const absent = runInstaller({ noCache: true });
  assert.equal(absent.requests.length, 0);
  assert.equal(absent.closed(), 0);

  // The pointer renders no visible loading text and redirects on a complete cache.
  const pointerHtml = fs.readFileSync('frontend/pointer/index.html', 'utf8');
  assert(!pointerHtml.includes('Loading...'), 'pointer page must not display Loading... text');
  assert(pointerHtml.includes('<p id="status" hidden></p>'), 'pointer status element must stay hidden');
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

  console.log('Installer checks passed: silent UI, cache events, marker, automatic caching, errors, close and pointer.');
})().catch(error => { console.error(error); process.exitCode = 1; });
