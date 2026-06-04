"""
ONE SESSION: save captcha -> wait input -> submit
Jalankan: timeout 90 python captcha_once.py
Trus: echo KODE > C:/Users/hp/Desktop/captcha_answer.txt
"""
import asyncio, base64, os, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from camoufox import AsyncCamoufox

nik = '3174081708950001'
answer_file = 'C:/Users/hp/Desktop/captcha_answer.txt'

async def main():
    b = await AsyncCamoufox(headless=True, humanize=True).__aenter__()
    p = await b.new_page()
    await p.goto('https://booking.kai.id/', wait_until='networkidle', timeout=60000)
    await asyncio.sleep(3)
    
    # Search YK->GMR
    await p.evaluate("""
        document.getElementById('origination').value='YK';
        document.getElementById('origination-flexdatalist').value='YK';
        document.getElementById('destination').value='GMR';
        document.getElementById('destination-flexdatalist').value='GMR';
        document.getElementById('departure_dateh').value='06-06-2026';
        document.getElementById('dewasa').value='1';
        document.getElementById('infant').value='0';
        document.querySelectorAll('.flexdatalist-results').forEach(r=>r.remove());
    """)
    await asyncio.sleep(0.3)
    async with p.expect_navigation(timeout=20000):
        await p.evaluate('document.getElementById("searchticket").submit();')
    await asyncio.sleep(3)
    
    # Click train
    await p.evaluate("""
        async () => {
            const train = document.querySelector('.list-kereta:not(.habis)');
            const form = train.querySelector('form');
            const fd = new FormData(form);
            const resp = await fetch(form.action, {
                method: 'POST', body: fd,
                headers: {'X-Requested-With': 'XMLHttpRequest'}
            });
            document.body.innerHTML = await resp.text();
        }
    """)
    await asyncio.sleep(2)
    
    # Save captcha
    captcha = await p.evaluate("""
        async () => {
            const img = document.querySelector('img[src*=captcha]');
            if (!img) return null;
            const canvas = document.createElement('canvas');
            canvas.width = img.naturalWidth || 180;
            canvas.height = img.naturalHeight || 50;
            const ctx = canvas.getContext('2d');
            ctx.drawImage(img, 0, 0);
            return canvas.toDataURL('image/png');
        }
    """)
    if captcha:
        with open('C:/Users/hp/Desktop/captcha.png', 'wb') as f:
            f.write(base64.b64decode(captcha.split(',')[1]))
        print('OK: captcha.png saved')
    
    await p.screenshot(path='C:/Users/hp/Desktop/form.png', full_page=True)
    print('OK: form.png saved')
    
    # Fill form
    await p.evaluate(f"""
        document.querySelector('[name=pemesan_title]').value = 'MR';
        document.querySelector('[name=pemesan_nama]').value = 'BUDI SANTOSO';
        document.querySelector('[name=pemesan_tandapengenal]').value = 'ktp';
        document.querySelector('[name=pemesan_notandapengenal]').value = '{nik}';
        document.querySelector('[name=pemesan_nohp]').value = '081234567890';
        document.querySelector('[name=pemesan_email]').value = 'budi@email.com';
        document.querySelector('[name=pemesan_alamat]').value = 'JL MERDEKA NO 1 JAKARTA';
        document.querySelector('[name="penumpang_title[]"]').value = 'MR';
        document.querySelector('[name="penumpang_nama[]"]').value = 'BUDI SANTOSO';
        document.querySelector('[name="penumpang_tandapengenal[]"]').value = 'ktp';
        document.querySelector('[name="penumpang_notandapengenal[]"]').value = '{nik}';
        document.getElementById('setuju').checked = true;
    """)
    print('OK: form filled')
    
    # Hapus answer file lama
    if os.path.exists(answer_file):
        os.remove(answer_file)
    
    print('\n=========== LIHAT CAPTCHA ===========')
    print('File: C:\\Users\\hp\\Desktop\\captcha.png')
    print('Ketik jawaban: echo KODE > captcha_answer.txt')
    print('======================================\n')
    
    # Wait for answer
    start = time.time()
    answered = False
    while time.time() - start < 120:
        if os.path.exists(answer_file):
            with open(answer_file) as f:
                captcha_text = f.read().strip()
            if captcha_text:
                print(f'Captcha received: [{captcha_text}]')
                answered = True
                break
        await asyncio.sleep(1)
    
    if not answered:
        print('Timeout!')
        await b.close()
        return
    
    # Submit
    result = await p.evaluate(f"""
        async () => {{
            document.getElementById('captcha').value = '{captcha_text}';
            const form = document.getElementById('pesanan');
            const fd = new FormData(form);
            const resp = await fetch(form.action, {{
                method: 'POST', body: fd,
                headers: {{'X-Requested-With': 'XMLHttpRequest'}}
            }});
            const text = await resp.text();
            try {{
                const json = JSON.parse(text);
                return {{ status: resp.status, errors: json.errors, type: 'json' }};
            }} catch(e) {{
                const hasSeat = text.includes('data-gerbang') || text.includes('seat') || text.includes('gerbong');
                const title = (text.match(/<title>([^<]+)<\\/title>/i) || ['',''])[1];
                return {{ status: resp.status, type: 'html', title: title, hasSeat: hasSeat, len: text.length }};
            }}
        }}
    """)
    
    print('\n=== RESULT ===')
    for k, v in result.items():
        if isinstance(v, dict):
            print(f'{k}:')
            for k2, v2 in v.items():
                print(f'  {k2}: {v2}')
        else:
            print(f'{k}: {v}')
    
    if result.get('type') == 'html' and result.get('hasSeat'):
        await p.screenshot(path='C:/Users/hp/Desktop/seat.png', full_page=True)
        print('Seat page saved to Desktop/seat.png')
    
    await b.close()

asyncio.run(main())
