"""Transport-only wrapper for the locked extractor; exact pinned files."""
import io,runpy,sys,urllib.request
from pathlib import Path
cache=Path(sys.argv[1])
out=sys.argv[2]
original=urllib.request.urlopen
def read(url, *args, **kwargs):
    if not url.startswith("https://raw.githubusercontent.com/DoriaXiao/anchor-dif/4686b957a85948b54b88ea8c86611984e48d9801/data/constat/"):
        raise ValueError("unexpected source")
    return io.BytesIO((cache/url.rsplit("/",1)[-1]).read_bytes())
urllib.request.urlopen=read
sys.argv=["prepare.py",out]
try: runpy.run_path("prepare.py",run_name="__main__")
finally: urllib.request.urlopen=original
