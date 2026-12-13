ObjC.import('Foundation');

function readFile(p) {
  const s = $.NSString.stringWithContentsOfFileEncodingError(p, $.NSUTF8StringEncoding, null);
  return ObjC.unwrap(s);
}

function run(argv) {
  const jsPath = argv[0];
  const urlMatch = argv[1] || '';
  const outPath = argv[2] || '';
  const code = readFile(jsPath);
  const app = Application('Arc');
  const wins = app.windows();
  let target = null;
  let found = [];
  for (const w of wins) {
    let tabs;
    try { tabs = w.tabs(); } catch (e) { continue; }
    for (const t of tabs) {
      let url = '';
      try { url = t.url(); } catch (e) { continue; }
      found.push(url);
      if (urlMatch && url.indexOf(urlMatch) !== -1) { target = t; break; }
    }
    if (target) break;
  }
  if (!target && !urlMatch) target = app.windows[0].activeTab();
  if (!target) return 'TAB_NOT_FOUND';
  let result;
  try {
    result = target.execute({ javascript: code });
  } catch (e) {
    result = 'EXEC_ERROR: ' + e.message;
  }
  const text = typeof result === 'string' ? result : JSON.stringify(result);
  if (outPath) {
    $.NSString.stringWithString(text).writeToFileAtomicallyEncodingError(outPath, true, $.NSUTF8StringEncoding, null);
  }
  return text;
}
