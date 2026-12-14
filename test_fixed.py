import sys, json, tempfile, threading, functools, io, time
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
from PIL import Image
root=Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).parent).resolve(); out=Path(sys.argv[2] if len(sys.argv)>2 else 'test-result.json').resolve()
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root))); threading.Thread(target=server.serve_forever,daemon=True).start(); url=f'http://127.0.0.1:{server.server_port}/index.html'
results=[]
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None,headless=True,args=['--no-sandbox'])
 def run(id,fn):
  context=browser.new_context(accept_downloads=True); page=context.new_page(); errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
  try:
   page.goto(url);page.wait_for_function("typeof artReady!=='undefined' && artReady && !!db",timeout=15000); page.wait_for_timeout(100); evidence=fn(page); assert not errors,errors; results.append(dict(id=id,result='PASS',observed=evidence))
  except Exception as e: results.append(dict(id=id,result='FAIL',observed=str(e)[:1000],page_errors=errors))
  finally: context.close()
 def buf(fmt):
  o=io.BytesIO();Image.new('RGB',(40,30),(224,20,50)).save(o,format=fmt);return o.getvalue()
 def upload(p):
  for fmt,ext,mime in [('PNG','png','image/png'),('JPEG','jpg','image/jpeg')]:
   p.evaluate("document.querySelector('#status').textContent=''");p.locator('#file').set_input_files(dict(name='synthetic.'+ext,mimeType=mime,buffer=buf(fmt)));p.wait_for_function("document.querySelector('#status').textContent.includes('이미지 불러오기 완료') && !!img"); assert p.evaluate('!!s.image && img.width===40');p.wait_for_timeout(100)
  return '합성 PNG/JPEG 40×30, 디코딩 및 상태 표시 확인'
 def msg(p,m):
  p.locator('#msg').fill(m);p.locator('#msg').press('Tab')
 def text(p):
  before=p.locator('#canvas').evaluate('(c)=>c.toDataURL()');msg(p,'보안과 AI Security');assert p.evaluate('s.msg')=='보안과 AI Security'; assert p.locator('#canvas').evaluate('(c)=>c.toDataURL()')!=before;return '입력값 일치, 캔버스 픽셀 변경'
 def ratios(p):
  for r,w,h in [('1:1',1080,1080),('4:5',1080,1350),('9:16',1080,1920)]:
   p.locator(f'[data-ratio="{r}"]').click();assert p.locator('#canvas').evaluate('(c)=>[c.width,c.height]')==[w,h]
  return '1080×1080, 1080×1350, 1080×1920'
 def download(p,f,r,m,w,h):
  p.locator(f'[data-ratio="{r}"]').click();msg(p,m);p.locator('#download').click();p.locator('#format').select_option(f)
  with p.expect_download(timeout=15000) as d:p.locator('#downloadConfirm').click()
  import base64
  reference=p.locator('#canvas').evaluate('(c)=>c.toDataURL("image/png")').split(',',1)[1]
  with Image.open(io.BytesIO(base64.b64decode(reference))) as ref, Image.open(d.value.path()) as im:
   assert im.format==f.upper() and im.size==(w,h); im.load()
   if f=='png': assert im.convert('RGBA').tobytes()==ref.convert('RGBA').tobytes()
   else:
    from PIL import ImageChops, ImageStat
    white=Image.new('RGB',ref.size,'white');white.paste(ref.convert('RGB'),mask=ref.convert('RGBA').getchannel('A'));assert max(ImageStat.Stat(ImageChops.difference(im.convert('RGB'),white)).mean)<8
  assert p.evaluate('s.msg')==m
  return f'{f.upper()} {w}×{h}, 실제 파일 디코딩 성공; 문구 상태={p.evaluate("s.msg")}'
 def save(p):
  msg(p,'Template A');p.locator('#name').fill('T05-TEST');p.locator('#save').click();p.wait_for_function("document.querySelector('#status').textContent==='템플릿 저장 완료'")
 def load(p):
  p.get_by_role('button',name='불러오기',exact=True).click();p.wait_for_function("document.querySelector('#status').textContent==='템플릿 불러오기 완료'")
 def crud1(p):
  save(p);msg(p,'other');load(p);assert p.locator('#msg').input_value()=='Template A';return 'T05-TEST / Template A 복원'
 def crud2(p):
  save(p);msg(p,'Template B');p.locator('#update').click();p.wait_for_function("document.querySelector('#cards').textContent.includes('Template B')");p.reload();p.wait_for_function("document.querySelector('#cards').textContent.includes('Template B')");load(p);assert p.locator('#msg').input_value()=='Template B';p.once('dialog',lambda d:d.accept());p.get_by_role('button',name='삭제',exact=True).click();p.wait_for_function("document.querySelector('#status').textContent==='삭제 완료'");p.reload();p.wait_for_function('!!db');p.wait_for_timeout(250);assert not p.locator('#cards').get_by_text('T05-TEST').count();return '수정과 삭제 각각 새로고침 후 확인'
 def undo(p):
  msg(p,'A');msg(p,'B');p.locator('#undo').click();assert p.locator('#msg').input_value()=='A';return 'B→A'
 def redo(p):
  undo(p);p.locator('#redo').click();assert p.locator('#msg').input_value()=='B';return 'A→B'
 def invalid(p):
  msg(p,'');assert p.evaluate('s.msg')=='';msg(p,'가'*1000);assert p.evaluate('s.msg.length')==1000;p.locator('#file').set_input_files(dict(name='test.txt',mimeType='text/plain',buffer=b'not an image'));p.wait_for_function("document.querySelector('#status').textContent.includes('PNG 또는 JPEG만')");assert p.evaluate('s.image===null');msg(p,'정상 편집');assert p.evaluate('s.msg')=='정상 편집';return '빈 문구·1000자·TXT 거부 후 정상 편집'
 for id,fn in [('T01',upload),('T02',text),('T03',ratios),('T04',lambda p:download(p,'png','1:1','PNG TEST',1080,1080)),('T05',lambda p:download(p,'jpeg','4:5','JPEG TEST',1080,1350)),('T06',crud1),('T07',crud2),('T08',undo),('T09',redo),('T10',invalid)]:run(id,fn)
 browser.close()
server.shutdown(); report=dict(test_count=10,pass_count=sum(r['result']=='PASS' for r in results),error_round_count=int(any(r['result']=='FAIL' for r in results)),results=results);out.write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False,indent=2))
