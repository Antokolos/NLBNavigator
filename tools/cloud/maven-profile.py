"""Генерация локальных настроек Maven без вывода параметров прокси."""
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
from xml.etree.ElementTree import Element, ElementTree, SubElement, parse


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


def verify_forks(source, output):
    expected = {"user.home": output / "home", "java.io.tmpdir": output / "tmp",
                "java.util.prefs.userRoot": output / "prefs/user",
                "java.util.prefs.systemRoot": output / "prefs/system"}
    reports = sorted(source.glob("*/target/surefire-reports/TEST-*.xml"))
    if not reports:
        raise SystemExit("Нет отчётов Surefire для проверки изоляции")
    for report in reports:
        properties = {node.get("name"): node.get("value") for node in parse(report).findall("properties/property")}
        for name, path in expected.items():
            if properties.get(name) != str(path):
                raise SystemExit(f"Изоляция JVM нарушена: {report.name}, {name}")
    print(f"Отчётов Surefire с изолированными home, tmp и Preferences: {len(reports)}")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--verify-forks":
        verify_forks(Path(sys.argv[2]), Path(sys.argv[3]))
    elif len(sys.argv) == 2:
        proxy_settings(Path(sys.argv[1]))
    else:
        raise SystemExit("Укажите путь settings.xml или --verify-forks SOURCE RUN")
