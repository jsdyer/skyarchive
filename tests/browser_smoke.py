"""Check the built app at its actual Pages subpath using deterministic data."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import csv, json, os, re, shutil, tempfile, threading
from datetime import datetime, timedelta, timezone
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
SLUG='skyarchive'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def main():
    with tempfile.TemporaryDirectory() as temporary:
        shutil.copytree(ROOT/'dist',Path(temporary)/SLUG)
        assets=Path(temporary)/'assets';assets.mkdir();(assets/'tool-metrics.js').write_text('')
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=temporary))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
                page=browser.new_page(viewport={'width':1280,'height':900})
                errors=[];failed=[]
                page.on('pageerror',lambda error:errors.append(str(error)))
                page.on('console',lambda message:errors.append(message.text) if message.type=='error' else None)
                page.on('response',lambda response:failed.append(response.url) if response.status>=400 and response.url.startswith('http://127.0.0.1:') else None)
                pass
                response=page.goto(f'http://127.0.0.1:{server.server_port}/{SLUG}/')
                assert response.ok
                expect(page.locator('h1')).to_be_visible()
                expect(page.locator('#records article').first).to_be_visible()
                page.set_viewport_size({'width':320,'height':700})
                page.locator('#next').click()
                page.locator('#facet-a').select_option('Webb (JWST)')
                for name in ['Andromeda', 'Orion', 'Whirlpool', 'Horsehead']:
                    chip = page.get_by_role('button', name=name, exact=True)
                    chip.click()
                    expect(chip).to_have_attribute('aria-pressed','true')
                    expect(page.locator('#query')).to_have_value(name)
                    expect(page.locator('#facet-a')).to_have_value('')
                    expect(page.locator('#status')).to_be_in_viewport()
                    expect(page.locator('#records h3').first).to_contain_text(name)
                    assert 'q=' + name in page.url
                page.reload()
                expect(page.locator('#records h3').first).to_contain_text('Horsehead')
                page.get_by_role('button', name='Reset', exact=True).click()
                expect(page.locator('#query')).to_have_value('')
                expect(page.locator('#records article')).to_have_count(18)
                assert 'q=' not in page.url
                page.set_viewport_size({'width':1280,'height':900})
                page.locator('#query').fill('Messier 1')
                titles = page.locator('#records h3').all_text_contents()
                assert titles and all('Crab Nebula' in title for title in titles)
                page.locator('#query').fill('No matching fixture')
                expect(page.locator('#records article')).to_have_count(0)
                # Use the selected Hubble pair, independent of the weekly observation order.
                page.locator('#query').fill('Pillars')
                page.locator('#facet-a').select_option('Hubble (HST)')
                page.locator('[data-um="1.4"]').click()
                expect(page.locator('#records article')).to_have_count(2)
                page.locator('#um').press('Enter')
                expect(page.locator('#status')).to_be_focused()
                page.locator('#pair-matches').click()
                expect(page.locator('#overlap')).to_contain_text('1.394 to 1.406 µm')
                page.reload()
                expect(page.locator('#um')).to_have_value('1.4')
                expect(page.locator('#band-chart i')).to_have_count(2)
                expect(page.locator('#overlap')).to_contain_text('1.394 to 1.406 µm')
                page.locator('#compare .to-search').click()
                expect(page.locator('#query')).to_be_focused()
                page.locator('#um').fill('1,394')
                expect(page.locator('#records article')).to_have_count(2)
                page.locator('#um').fill('1.407')
                expect(page.locator('#records article')).to_have_count(1)
                page.locator('#um').fill('invalid')
                expect(page.locator('#um')).to_have_attribute('aria-invalid','true')
                expect(page.locator('#export')).to_be_disabled()
                page.locator('#all-bands').click()
                expect(page.locator('#records article')).to_have_count(3)
                expect(page.locator('#um')).to_be_focused()
                assert 'um=' not in page.url
                page.locator('#clear-filters').click()
                page.locator('#query').fill('Orion')
                expect(page.locator('#records article').first).to_be_visible()
                with page.expect_download() as dl:
                    page.locator('#export').click()
                with Path(dl.value.path()).open(newline='') as stream:
                    exported = list(csv.DictReader(stream))
                assert exported and all('Orion' in row['Target'] and row['Observation ID'] for row in exported)
                page.get_by_role('link', name='Explore Hubble and Webb observations of the Pillars of Creation').click()
                expect(page.locator('tbody tr')).to_have_count(6)
                page.get_by_role('link', name='Compare Hubble’s F110W and F160W infrared observations').click()
                hst = 'hst_13926_03_wfc3_ir_f110w'
                webb = 'jw02739-o002_t001_miri_f770w'
                expect(page.locator('#pair-left')).to_have_value(hst)
                expect(page.locator('#pair-right')).to_have_value('hst_13926_03_wfc3_ir_f160w')
                page.locator('#pair-right').select_option(webb)
                expect(page.locator('#compare tbody')).to_contain_text('MIRI/IMAGE')
                expect(page.locator('#pair-link')).to_have_attribute('href',re.compile(webb))
                page.reload()
                expect(page.locator('#pair-left')).to_have_value(hst)
                expect(page.locator('#pair-right')).to_have_value(webb)
                page.evaluate("id => location.hash = 'compare=missing&with=' + id", webb)
                expect(page.locator('#compare-status')).to_contain_text('first linked observation is missing')
                expect(page.locator('#pair-right')).to_have_value(webb)
                expect(page.locator('#compare table')).to_be_hidden()
                expect(page.locator('#pair-link')).to_be_hidden()
                expect(page.locator('#compare .bands')).to_be_hidden()
                page.locator('#pair-left').select_option(hst)
                expect(page.locator('#pair-link')).to_be_visible()
                expect(page.locator('#compare table')).to_be_visible()
                expect(page.locator('#compare .bands')).to_be_visible()
                assert 'missing' not in page.url
                page.locator('#query').fill(hst)
                page.get_by_role('button', name='Compare observation ' + hst, exact=True).click()
                expect(page.locator('#pair-right')).to_be_focused()
                for width,height in [(1280,900),(390,844),(320,700)]:
                    page.set_viewport_size({'width':width,'height':height})
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), f'horizontal overflow at {width}px'
                page.goto(f'http://127.0.0.1:{server.server_port}/{SLUG}/')
                page.locator('a[href="./neossat/"]').click()
                expect(page.locator('#summary')).to_contain_text('21 records')
                for width in (320, 1280):
                    page.set_viewport_size({'width': width, 'height': 840})
                    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                    page.click('#example button')
                    expect(page.locator('tbody tr')).to_have_count(2)
                    page.select_option('#project', 'C4P005')
                    expect(page.locator('tbody tr')).to_have_count(1)
                    expect(page.locator('tbody a')).to_have_attribute('href',re.compile('2022262053604_cord.fits$'))
                    with page.expect_download() as download:
                        page.click('#export')
                    with download.value.path().open() as data:
                        matches = list(csv.DictReader(data))
                    assert len(matches) == 1 and matches[0]['exposure_s'] == '15.0049'
                    page.fill('#query', 'xyz-no-match')
                    assert page.is_disabled('#export')
                    page.click('#clear')
                    expect(page.locator('tbody tr')).to_have_count(21)
                assert not errors,errors
                assert not failed,failed
                browser.close()
            print(SLUG+': subpath, interaction, JavaScript errors and mobile overflow checks passed')
        finally:server.shutdown();server.server_close()
if __name__=='__main__':main()
