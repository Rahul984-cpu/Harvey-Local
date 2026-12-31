"""Extract a permitted, previously saved public HTML page into a local evidence file."""
import argparse
from pathlib import Path
from bs4 import BeautifulSoup

def extract(html):
    soup=BeautifulSoup(html,"html.parser")
    for tag in soup.select("script,style,nav,footer,header,aside,form,noscript"):
        tag.decompose()
    main=soup.select_one("article,main") or soup
    return "\n".join(" ".join(p.stripped_strings) for p in main.select("h1,h2,h3,p,li") if p.get_text(strip=True))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    with args.output.open("x",encoding="utf8") as f:
        f.write(extract(args.html.read_bytes()))
