import http.server, math, struct
rate = 8000; samples = b"".join(struct.pack("<h", int(6000 * math.sin(i / 6))) for i in range(rate * 60))
wav = b"RIFF" + struct.pack("<I", 36 + len(samples)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16) + b"data" + struct.pack("<I", len(samples)) + samples
page = b"""<meta name=viewport content='width=device-width'><title>Tone</title><button style='width:100%;height:60vh;font-size:40px' onclick="start()">Play</button><p id=p style='font-size:28px'></p><audio id=a src=/tone.wav></audio><script>
const native = 'mediaSession' in navigator; p.textContent = 'WebView has mediaSession: ' + native;
function start() { const data = {title:'Card test',artist:'Ardia',artwork:[{src:'https://www.google.com/images/branding/googleg/1x/googleg_standard_color_128dp.png',sizes:'128x128',type:'image/png'}]};
if (native) navigator.mediaSession.metadata = new MediaMetadata(data); else Object.defineProperty(navigator, 'mediaSession', {value: {metadata: data, playbackState: 'playing'}}); a.play(); }</script>"""
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body, kind = (wav, "audio/wav") if self.path == "/tone.wav" else (page, "text/html")
        self.send_response(200); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
http.server.ThreadingHTTPServer(("0.0.0.0", 8080), H).serve_forever()
