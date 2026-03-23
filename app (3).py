from flask import Flask, request, jsonify, render_template_string, send_from_directory
import os, uuid, json
from werkzeug.utils import secure_filename

app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
DATA_FILE = 'grove_data.json'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def load_images():
    try:
        with open(DATA_FILE) as f:
            return json.load(f)
    except:
        return []

def save_images(images):
    with open(DATA_FILE, 'w') as f:
        json.dump(images, f)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/images')
def get_images():
    return jsonify(load_images())

@app.route('/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file provided'}), 400
    file = request.files['file']
    if not file.filename or not allowed_file(file.filename):
        return jsonify({'success': False, 'error': 'File type not allowed'}), 400
    original = secure_filename(file.filename)
    ext = original.rsplit('.', 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    save_path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(save_path)
    size = os.path.getsize(save_path)
    images = load_images()
    entry = {'filename': filename, 'original': original, 'size': size}
    images.append(entry)
    save_images(images)
    return jsonify({'success': True, 'image': entry, 'total': len(images)})

@app.route('/uploads/<filename>')
def serve_upload(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>PhotoGrove</title>
  <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,700;0,900;1,400&family=DM+Mono:wght@300;400&display=swap" rel="stylesheet"/>
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    :root {
      --bg:      #060d06;
      --border:  #1a281a;
      --accent:  #e8c97e;
      --text:    #e2ddd4;
      --muted:   #4a5e4a;
      --success: #7ec4a0;
      --error:   #e07070;
    }
    body {
      background: var(--bg);
      color: var(--text);
      font-family: 'DM Mono', monospace;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 40px 20px 80px;
    }

    /* Header */
    header {
      text-align: center;
      margin-bottom: 28px;
      animation: fadeDown 0.9s ease both;
    }
    .eyebrow {
      font-size: 10px;
      letter-spacing: 0.38em;
      color: var(--accent);
      text-transform: uppercase;
      margin-bottom: 10px;
    }
    h1 {
      font-family: 'Playfair Display', serif;
      font-size: clamp(2.6rem, 6vw, 4.5rem);
      font-weight: 900;
      line-height: 1;
      letter-spacing: -0.02em;
    }
    h1 em { color: var(--accent); font-style: italic; }
    .subtitle {
      margin-top: 10px;
      font-size: 10px;
      color: var(--muted);
      letter-spacing: 0.12em;
    }

    /* Tree */
    .grove-wrap {
      position: relative;
      width: 520px;
      max-width: 100%;
      animation: fadeUp 0.9s 0.2s ease both;
    }
    #treeSVG { width: 100%; height: auto; display: block; }

    /* Stage cross-fades */
    #g0,#g1,#g2,#g3,#g4,#g5 {
      opacity: 0;
      transition: opacity 2s cubic-bezier(0.4,0,0.2,1);
    }
    #photoLeaves {
      opacity: 0;
      transition: opacity 2s ease;
    }
    .stage-0 #g0 { opacity: 1; }
    .stage-1 #g1 { opacity: 1; }
    .stage-2 #g2 { opacity: 1; }
    .stage-3 #g3 { opacity: 1; }
    .stage-4 #g4 { opacity: 1; }
    .stage-5 #g5 { opacity: 1; }
    .stage-5 #photoLeaves { opacity: 1; }

    /* Stage info */
    .stage-info {
      text-align: center;
      margin-top: 10px;
      animation: fadeUp 0.9s 0.35s ease both;
    }
    .stage-label {
      font-family: 'Playfair Display', serif;
      font-size: 1.05rem;
      font-style: italic;
      color: var(--accent);
      transition: all 0.4s ease;
    }
    .stage-sublabel {
      font-size: 10px;
      color: var(--muted);
      letter-spacing: 0.1em;
      margin-top: 4px;
    }
    .stage-pips {
      display: flex;
      gap: 9px;
      justify-content: center;
      margin-top: 12px;
    }
    .pip {
      width: 7px; height: 7px;
      border-radius: 50%;
      background: var(--border);
      transition: background 0.5s, transform 0.4s cubic-bezier(0.34,1.56,0.64,1);
    }
    .pip.done   { background: var(--muted); }
    .pip.active { background: var(--accent); transform: scale(1.55); }

    /* Upload */
    .upload-wrap {
      margin-top: 30px;
      width: 100%;
      max-width: 500px;
      animation: fadeUp 0.9s 0.5s ease both;
    }
    .drop-zone {
      border: 1px dashed var(--border);
      border-radius: 3px;
      padding: 26px 22px;
      text-align: center;
      cursor: pointer;
      position: relative;
      transition: border-color 0.2s, background 0.2s;
    }
    .drop-zone:hover, .drop-zone.over {
      border-color: var(--accent);
      background: rgba(232,201,126,0.03);
    }
    .drop-zone input {
      position: absolute; inset: 0;
      opacity: 0; cursor: pointer;
      width: 100%; height: 100%;
    }
    .dz-icon { font-size: 24px; display: block; margin-bottom: 8px; opacity: 0.5; }
    .drop-zone h3 {
      font-family: 'Playfair Display', serif;
      font-size: 0.95rem; font-weight: 700; margin-bottom: 4px;
    }
    .drop-zone p { font-size: 10px; color: var(--muted); letter-spacing: 0.05em; }
    .progress-bar {
      height: 2px; background: var(--border);
      border-radius: 1px; overflow: hidden;
      margin-top: 10px; display: none;
    }
    .progress-fill {
      height: 100%; background: var(--accent);
      width: 0%; transition: width 0.3s;
    }
    .status {
      margin-top: 9px; font-size: 10px;
      color: var(--muted); text-align: center;
      min-height: 16px; letter-spacing: 0.06em;
    }
    .status.ok  { color: var(--success); }
    .status.err { color: var(--error); }

    /* Animations */
    @keyframes fadeDown {
      from { opacity:0; transform:translateY(-18px); }
      to   { opacity:1; transform:translateY(0); }
    }
    @keyframes fadeUp {
      from { opacity:0; transform:translateY(18px); }
      to   { opacity:1; transform:translateY(0); }
    }
    @keyframes groveShake {
      0%,100% { transform:rotate(0deg); }
      20%     { transform:rotate(0.8deg); }
      40%     { transform:rotate(-0.8deg); }
      60%     { transform:rotate(0.5deg); }
      80%     { transform:rotate(-0.3deg); }
    }
    .shake { animation: groveShake 0.55s ease both; }
  </style>
</head>
<body>

<header>
  <p class="eyebrow">Living Archive</p>
  <h1>Photo<em>Grove</em></h1>
  <p class="subtitle">Each image planted becomes a leaf — watch your grove grow</p>
</header>

<div class="grove-wrap" id="groveWrap">
  <svg id="treeSVG" viewBox="0 0 500 500" xmlns="http://www.w3.org/2000/svg">
    <defs id="svgDefs"></defs>

    <!-- STAGE 0 : bare earth -->
    <g id="g0">
      <ellipse cx="250" cy="466" rx="170" ry="27" fill="#3a2510"/>
      <ellipse cx="250" cy="458" rx="118" ry="17" fill="#4a3018"/>
      <ellipse cx="250" cy="451" rx="10"  ry="6"  fill="#5a3820"/>
    </g>

    <!-- STAGE 1 : first sprout -->
    <g id="g1">
      <ellipse cx="250" cy="466" rx="170" ry="27" fill="#3a2510"/>
      <ellipse cx="250" cy="458" rx="118" ry="17" fill="#4a3018"/>
      <path d="M 250,450 Q 246,432 249,414 Q 251,402 250,390"
            stroke="#538a36" stroke-width="5" fill="none" stroke-linecap="round"/>
      <ellipse cx="237" cy="389" rx="17" ry="9"  fill="#68a840" transform="rotate(-38 237 389)"/>
      <ellipse cx="263" cy="387" rx="17" ry="9"  fill="#68a840" transform="rotate(38 263 387)"/>
      <ellipse cx="250" cy="383" rx="6"  ry="8"  fill="#9dd450"/>
    </g>

    <!-- STAGE 2 : small sapling -->
    <g id="g2">
      <ellipse cx="250" cy="466" rx="170" ry="27" fill="#3a2510"/>
      <ellipse cx="250" cy="458" rx="118" ry="17" fill="#4a3018"/>
      <path d="M 244,458 Q 243,418 244,388 Q 246,374 250,372
               Q 254,374 256,388 Q 257,418 256,458 Z" fill="#6b4423"/>
      <ellipse cx="250" cy="352" rx="44" ry="32" fill="#2e7d32"/>
      <ellipse cx="230" cy="362" rx="32" ry="23" fill="#388e3c"/>
      <ellipse cx="270" cy="362" rx="32" ry="23" fill="#388e3c"/>
      <ellipse cx="250" cy="368" rx="36" ry="21" fill="#43a047"/>
    </g>

    <!-- STAGE 3 : growing sapling with branch stubs -->
    <g id="g3">
      <ellipse cx="250" cy="466" rx="170" ry="27" fill="#3a2510"/>
      <ellipse cx="250" cy="458" rx="118" ry="17" fill="#4a3018"/>
      <path d="M 242,458 Q 240,408 241,364 Q 243,344 250,340
               Q 257,344 259,364 Q 260,408 258,458 Z" fill="#6b4423"/>
      <path d="M 245,378 Q 218,362 200,354" stroke="#6b4423" stroke-width="7"
            fill="none" stroke-linecap="round"/>
      <path d="M 255,378 Q 282,362 300,354" stroke="#6b4423" stroke-width="7"
            fill="none" stroke-linecap="round"/>
      <ellipse cx="250" cy="302" rx="74" ry="55" fill="#2e7d32"/>
      <ellipse cx="206" cy="332" rx="52" ry="39" fill="#388e3c"/>
      <ellipse cx="294" cy="332" rx="52" ry="39" fill="#388e3c"/>
      <ellipse cx="250" cy="325" rx="60" ry="46" fill="#43a047"/>
      <ellipse cx="194" cy="350" rx="22" ry="15" fill="#4caf50"/>
      <ellipse cx="306" cy="350" rx="22" ry="15" fill="#4caf50"/>
    </g>

    <!-- STAGE 4 : young tree, full branches -->
    <g id="g4">
      <ellipse cx="250" cy="466" rx="170" ry="27" fill="#3a2510"/>
      <ellipse cx="250" cy="458" rx="118" ry="17" fill="#4a3018"/>
      <path d="M 239,458 Q 237,395 238,344 Q 241,320 250,314
               Q 259,320 262,344 Q 263,395 261,458 Z" fill="#6b4423"/>
      <path d="M 245,425 Q 244,382 245,352" stroke="#5a3820" stroke-width="2" fill="none" opacity="0.45"/>
      <path d="M 255,420 Q 256,378 255,348" stroke="#5a3820" stroke-width="2" fill="none" opacity="0.45"/>
      <path d="M 243,362 Q 200,336 168,322" stroke="#6b4423" stroke-width="9"  fill="none" stroke-linecap="round"/>
      <path d="M 172,326 Q 150,306 140,296" stroke="#6b4423" stroke-width="6"  fill="none" stroke-linecap="round"/>
      <path d="M 257,362 Q 300,336 332,322" stroke="#6b4423" stroke-width="9"  fill="none" stroke-linecap="round"/>
      <path d="M 328,326 Q 350,306 360,296" stroke="#6b4423" stroke-width="6"  fill="none" stroke-linecap="round"/>
      <path d="M 250,330 Q 248,305 246,284" stroke="#6b4423" stroke-width="8"  fill="none" stroke-linecap="round"/>
      <ellipse cx="250" cy="228" rx="114" ry="83" fill="#2e7d32"/>
      <ellipse cx="178" cy="272" rx="78"  ry="58" fill="#388e3c"/>
      <ellipse cx="322" cy="272" rx="78"  ry="58" fill="#388e3c"/>
      <ellipse cx="250" cy="268" rx="90"  ry="66" fill="#43a047"/>
      <ellipse cx="172" cy="237" rx="60"  ry="47" fill="#2e7d32"/>
      <ellipse cx="328" cy="237" rx="60"  ry="47" fill="#2e7d32"/>
      <ellipse cx="250" cy="198" rx="75"  ry="57" fill="#388e3c"/>
      <ellipse cx="228" cy="210" rx="32"  ry="23" fill="#4caf50" opacity="0.55"/>
      <ellipse cx="274" cy="218" rx="29"  ry="21" fill="#4caf50" opacity="0.45"/>
    </g>

    <!-- STAGE 5 : full tree — ghost canopy holds photo-leaves -->
    <g id="g5">
      <ellipse cx="250" cy="466" rx="170" ry="27" fill="#3a2510"/>
      <ellipse cx="250" cy="458" rx="118" ry="17" fill="#4a3018"/>
      <path d="M 237,458 Q 235,392 237,342 Q 240,315 250,308
               Q 260,315 263,342 Q 265,392 263,458 Z" fill="#6b4423"/>
      <path d="M 244,422 Q 243,380 244,350" stroke="#5a3820" stroke-width="2" fill="none" opacity="0.45"/>
      <path d="M 256,418 Q 257,376 256,346" stroke="#5a3820" stroke-width="2" fill="none" opacity="0.45"/>
      <path d="M 242,358 Q 198,330 165,315" stroke="#6b4423" stroke-width="10" fill="none" stroke-linecap="round"/>
      <path d="M 169,319 Q 148,298 138,287" stroke="#6b4423" stroke-width="7"  fill="none" stroke-linecap="round"/>
      <path d="M 258,358 Q 302,330 335,315" stroke="#6b4423" stroke-width="10" fill="none" stroke-linecap="round"/>
      <path d="M 331,319 Q 352,298 362,287" stroke="#6b4423" stroke-width="7"  fill="none" stroke-linecap="round"/>
      <path d="M 250,325 Q 248,298 245,275" stroke="#6b4423" stroke-width="8"  fill="none" stroke-linecap="round"/>
      <!-- ghost canopy — semi-transparent so photos show through -->
      <ellipse cx="250" cy="220" rx="118" ry="86" fill="#143d14" fill-opacity="0.28"/>
      <ellipse cx="176" cy="266" rx="80"  ry="60" fill="#143d14" fill-opacity="0.28"/>
      <ellipse cx="324" cy="266" rx="80"  ry="60" fill="#143d14" fill-opacity="0.28"/>
      <ellipse cx="250" cy="264" rx="92"  ry="67" fill="#143d14" fill-opacity="0.28"/>
      <ellipse cx="170" cy="230" rx="62"  ry="49" fill="#143d14" fill-opacity="0.28"/>
      <ellipse cx="330" cy="230" rx="62"  ry="49" fill="#143d14" fill-opacity="0.28"/>
      <ellipse cx="250" cy="190" rx="76"  ry="58" fill="#143d14" fill-opacity="0.28"/>
      <ellipse cx="250" cy="220" rx="118" ry="86" fill="none" stroke="#2d7d32" stroke-width="1" opacity="0.35"/>
    </g>

    <!-- Photo leaves layer — populated dynamically -->
    <g id="photoLeaves"></g>
  </svg>
</div>

<div class="stage-info">
  <div class="stage-label"    id="stageLabel">Barren Earth</div>
  <div class="stage-sublabel" id="stageSub">Upload your first photo to begin</div>
  <div class="stage-pips">
    <div class="pip" id="pip1"></div>
    <div class="pip" id="pip2"></div>
    <div class="pip" id="pip3"></div>
    <div class="pip" id="pip4"></div>
    <div class="pip" id="pip5"></div>
  </div>
</div>

<div class="upload-wrap">
  <div class="drop-zone" id="dropZone">
    <input type="file" id="fileInput" accept="image/*" multiple/>
    <span class="dz-icon">🌱</span>
    <h3>Drop images to plant them</h3>
    <p>PNG · JPG · GIF · WEBP · BMP &nbsp;·&nbsp; up to 16 MB each</p>
  </div>
  <div class="progress-bar" id="progressBar">
    <div class="progress-fill" id="progressFill"></div>
  </div>
  <div class="status" id="statusEl">Ready to grow your grove.</div>
</div>

<script>
  const STAGE_META = [
    { label: 'Barren Earth',  sub: 'Upload your first photo to begin' },
    { label: 'First Sprout',  sub: 'Stage 1 of 5 — A shoot breaks the soil' },
    { label: 'Young Sapling', sub: 'Stage 2 of 5 — Reaching toward the light' },
    { label: 'Branching Out', sub: 'Stage 3 of 5 — First branches unfurl' },
    { label: 'Young Tree',    sub: 'Stage 4 of 5 — Nearly a grove...' },
    { label: 'Full Grove',    sub: 'Stage 5 — Your memories live in the leaves' },
  ];

  // 42 leaf positions scattered across the stage-5 canopy area
  const LEAF_POS = [
    [250,142],[220,158],[280,158],
    [194,178],[250,172],[306,178],
    [166,200],[207,191],[250,187],[293,191],[334,200],
    [150,224],[189,216],[222,211],[250,209],[278,211],[311,216],[350,224],
    [144,252],[180,243],[213,237],[250,235],[287,237],[320,243],[356,252],
    [148,278],[179,269],[211,263],[250,261],[289,263],[321,269],[352,278],
    [163,302],[196,293],[223,289],[278,289],[304,293],[337,302],
    [180,322],[216,317],[284,317],[320,322],
  ];
  const LEAF_R = 22;

  const treeSVG     = document.getElementById('treeSVG');
  const photoLeaves = document.getElementById('photoLeaves');
  const svgDefs     = document.getElementById('svgDefs');
  const stageLabel  = document.getElementById('stageLabel');
  const stageSub    = document.getElementById('stageSub');
  const pips        = [1,2,3,4,5].map(i => document.getElementById('pip'+i));
  const groveWrap   = document.getElementById('groveWrap');
  const dropZone    = document.getElementById('dropZone');
  const fileInput   = document.getElementById('fileInput');
  const statusEl    = document.getElementById('statusEl');
  const progressBar = document.getElementById('progressBar');
  const progressFill= document.getElementById('progressFill');

  let allImages = [];
  let curStage  = 0;

  function stageFor(n) { return Math.min(5, n); }

  function updateStageUI(stage, count) {
    treeSVG.setAttribute('class', 'stage-' + stage);
    const m = STAGE_META[stage];
    stageLabel.textContent = stage === 5
      ? 'Full Grove  (' + count + ' photo' + (count !== 1 ? 's' : '') + ')'
      : m.label;
    stageSub.textContent = m.sub;
    pips.forEach((pip, i) => {
      pip.className = 'pip';
      if      (i + 1 < stage)  pip.classList.add('done');
      else if (i + 1 === stage) pip.classList.add('active');
    });
  }

  function addLeafToSVG(imgData, index, animate) {
    const NS  = 'http://www.w3.org/2000/svg';
    const pos = LEAF_POS[index % LEAF_POS.length];
    const cx  = pos[0], cy = pos[1];
    const clipId = 'clip-' + index;

    // Clip path
    const cp = document.createElementNS(NS, 'clipPath');
    cp.setAttribute('id', clipId);
    const cc = document.createElementNS(NS, 'circle');
    cc.setAttribute('cx', cx); cc.setAttribute('cy', cy); cc.setAttribute('r', LEAF_R);
    cp.appendChild(cc);
    svgDefs.appendChild(cp);

    // Group wrapper
    const g = document.createElementNS(NS, 'g');
    g.style.transformOrigin = cx + 'px ' + cy + 'px';

    // Background
    const bg = document.createElementNS(NS, 'circle');
    bg.setAttribute('cx', cx); bg.setAttribute('cy', cy);
    bg.setAttribute('r', LEAF_R); bg.setAttribute('fill', '#081208');
    g.appendChild(bg);

    // Photo
    const img = document.createElementNS(NS, 'image');
    img.setAttribute('href', '/uploads/' + imgData.filename);
    img.setAttribute('x', cx - LEAF_R); img.setAttribute('y', cy - LEAF_R);
    img.setAttribute('width', LEAF_R * 2); img.setAttribute('height', LEAF_R * 2);
    img.setAttribute('clip-path', 'url(#' + clipId + ')');
    img.setAttribute('preserveAspectRatio', 'xMidYMid slice');
    g.appendChild(img);

    // Border ring
    const ring = document.createElementNS(NS, 'circle');
    ring.setAttribute('cx', cx); ring.setAttribute('cy', cy);
    ring.setAttribute('r', LEAF_R + 2.5);
    ring.setAttribute('fill', 'none');
    ring.setAttribute('stroke', '#3a7a3a'); ring.setAttribute('stroke-width', '1.5');
    g.appendChild(ring);

    if (animate) {
      g.style.opacity   = '0';
      g.style.transform = 'scale(0)';
      g.style.transition= 'opacity 0.65s ease, transform 0.65s cubic-bezier(0.34,1.56,0.64,1)';
      photoLeaves.appendChild(g);
      requestAnimationFrame(() => requestAnimationFrame(() => {
        g.style.opacity   = '1';
        g.style.transform = 'scale(1)';
      }));
    } else {
      g.style.opacity   = '1';
      g.style.transform = 'scale(1)';
      photoLeaves.appendChild(g);
    }
  }

  function renderAllLeaves(images) {
    photoLeaves.innerHTML = '';
    Array.from(svgDefs.querySelectorAll('clipPath')).forEach(cp => cp.remove());
    images.forEach((img, i) => addLeafToSVG(img, i, false));
  }

  function shakeGrove() {
    groveWrap.classList.remove('shake');
    void groveWrap.offsetWidth;
    groveWrap.classList.add('shake');
    groveWrap.addEventListener('animationend', () => groveWrap.classList.remove('shake'), { once: true });
  }

  // Init — load existing images
  async function init() {
    const res = await fetch('/images');
    allImages = await res.json();
    renderAllLeaves(allImages);
    curStage = stageFor(allImages.length);
    updateStageUI(curStage, allImages.length);
  }

  // Upload
  function setStatus(msg, cls) {
    statusEl.textContent = msg;
    statusEl.className   = 'status ' + (cls || '');
  }

  dropZone.addEventListener('dragover',  e => { e.preventDefault(); dropZone.classList.add('over'); });
  dropZone.addEventListener('dragleave', () => dropZone.classList.remove('over'));
  dropZone.addEventListener('drop', e => {
    e.preventDefault(); dropZone.classList.remove('over');
    handleFiles(e.dataTransfer.files);
  });
  fileInput.addEventListener('change', () => handleFiles(fileInput.files));

  async function handleFiles(files) {
    if (!files.length) return;
    const arr = Array.from(files);
    progressBar.style.display = 'block';
    progressFill.style.width  = '0%';
    setStatus('Planting...');
    let done = 0;
    for (const f of arr) {
      await uploadOne(f);
      done++;
      progressFill.style.width = (done / arr.length * 100) + '%';
    }
    setTimeout(() => { progressBar.style.display = 'none'; }, 900);
    fileInput.value = '';
    setStatus('✓ ' + done + ' photo' + (done !== 1 ? 's' : '') + ' planted in your grove.', 'ok');
  }

  async function uploadOne(file) {
    const form = new FormData();
    form.append('file', file);
    try {
      const res  = await fetch('/upload', { method: 'POST', body: form });
      const data = await res.json();
      if (!data.success) { setStatus('Error: ' + data.error, 'err'); return; }

      allImages.push(data.image);
      const idx      = allImages.length - 1;
      const newStage = stageFor(allImages.length);

      // Leaf is animated only if stage 5 is already active (immediately visible)
      addLeafToSVG(data.image, idx, curStage === 5);

      shakeGrove();

      curStage = newStage;
      updateStageUI(newStage, allImages.length);
    } catch (e) {
      setStatus('Upload failed: ' + e.message, 'err');
    }
  }

  init();
</script>
</body>
</html>"""

if __name__ == '__main__':
    app.run(debug=True)
