"""Optional connected research CLI. Fetch one permitted public page and save its text."""
import argparse
import ipaddress
import socket
from pathlib import Path
from urllib.parse import urlsplit

def collect(url,output):
    import scrapy
    from scrapy.crawler import CrawlerProcess
    from import_page import extract
    parsed=urlsplit(url)
    if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Provide a public HTTPS URL")
    addresses=socket.getaddrinfo(parsed.hostname,parsed.port or 443,type=socket.SOCK_STREAM)
    if not all(ipaddress.ip_address(a[4][0]).is_global for a in addresses):
        raise ValueError("Only public websites are supported")
    class PublicPage(scrapy.Spider):
        name="sales_public_page"
        start_urls=[url]
        def parse(self,response):
            if "html" not in response.headers.get("Content-Type",b"").decode().lower():
                return
            text=extract(response.body)
            if text.strip():
                with output.open("x",encoding="utf8") as f:
                    f.write(response.url+"\n"+text[:24000])
    if output.exists():
        raise FileExistsError(output)
    job=CrawlerProcess({"ROBOTSTXT_OBEY":True,"USER_AGENT":"HarveyLocalResearch/1.0","DOWNLOAD_TIMEOUT":15,
                        "DOWNLOAD_MAXSIZE":2000000,"REDIRECT_ENABLED":False,"RETRY_ENABLED":False,
                        "COOKIES_ENABLED":False,"TELNETCONSOLE_ENABLED":False})
    job.crawl(PublicPage)
    job.start()
    if not output.exists():
        raise SystemExit("No evidence collected. See the crawler log.")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    collect(args.url,args.output)
