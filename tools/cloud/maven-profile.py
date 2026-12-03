"""Генерация локальных настроек Maven без вывода параметров прокси."""
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from xml.etree.ElementTree import Element, ElementTree, SubElement


def proxy_settings(target):
    value = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
    root = Element("settings")
    if value:
        try:
            proxy = urlsplit(value)
            host, port = proxy.hostname, proxy.port or 80
            if (proxy.scheme != "http" or not host or proxy.username is not None
                    or proxy.password is not None or proxy.path not in ("", "/")
                    or proxy.query or proxy.fragment or not re.fullmatch(r"[A-Za-z0-9.-]+", host)):
                raise ValueError
        except ValueError:
            raise SystemExit("Ожидался HTTP-прокси среды без встроенных учётных данных") from None
        entry = SubElement(SubElement(root, "proxies"), "proxy")
        for key, setting in {"id": "cloud", "active": "true", "protocol": "http",
                             "host": host, "port": str(port)}.items():
            SubElement(entry, key).text = setting
        # JVM использует эти параметры при обработке HTTPS-перенаправлений.
        print(f"-Dhttps.proxyHost={host} -Dhttps.proxyPort={port}")
    with target.open("xb") as stream:
        ElementTree(root).write(stream, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    proxy_settings(Path(sys.argv[1]))
