"""
Jalanin: python captcha_runner.py <captcha_code>
Atau: python captcha_runner.py              (tanpa arg, hanya simpan gambar)
"""
import asyncio, base64, sys, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
from camoufox import AsyncCamoufox

nik = '3174081708950001'
captcha_input = sys.argv[1] if len(sys.argv) > 1 else ''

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
    
    # Click train -> passenger form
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
    
    # Save captcha image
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
        print('[OK] Captcha saved to Desktop')
    
    await p.screenshot(path='C:/Users/hp/Desktop/form.png', full_page=True)
    print('[OK] Screenshot saved to Desktop')
    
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
    
    if not captcha_input:
        print('\nCaptcha: (none provided - gambar udah disimpan)')
        await b.close()
        return
    
    # Submit with captcha
    result = await p.evaluate(f"""
        async () => {{
            document.getElementById('captcha').value = '{captcha_input}';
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
                return {{ 
                    status: resp.status, type: 'html',
                    title: title, hasSeat: hasSeat,
                    len: text.length
                }};
            }}
        }}
    """)
    
    print('\n=== HASIL ===')
    for k, v in result.items():
        if isinstance(v, dict):
            print(f'{k}:')
            for k2, v2 in v.items():
                print(f'  {k2}: {v2}')
        else:
            print(f'{k}: {v}')
    
    await b.close()

asyncio.run(main())
