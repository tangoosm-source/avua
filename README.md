# avua
[![Release to PyPI](https://github.com/tangoosm-source/avua/actions/workflows/release.yml/badge.svg)](https://github.com/tangoosm-source/avua/actions/workflows/release.yml)
[![PyPI version](https://img.shields.io/pypi/v/avua.svg)](https://pypi.org/project/avua/)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/avua.svg)](https://pypi.org/project/avua/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![GitHub stars](https://img.shields.io/github/stars/tangoosm-source/avua.svg)](https://github.com/tangoosm-source/avua/stargazers)

Termux üzerinde Windows/macOS kaynak paketlerini çalıştıran, .NET 8 self-contained runtime içeren Python paketi.

## ✨ Özellikler

| Komut | İşlev |
|---|---|
| `avua` | .NET CoreCLR smoke test |
| `avua run <yol>` | .NET projesi / Python / Node / Batch çalıştır |
| `avua run-exec <ad>` | `~/.avua/builds/<ad>`'i çalıştır |
| `avua build <dizin>` | .NET projesini `linux-bionic-arm64` için derle |
| `avua build --all <sln>` | `.sln` içindeki tüm projeleri paralel derle |
| `avua pack <dizin>` | Kaynak projeyi `.deb` paketine dönüştür |
| `avua shim <ad>` | Windows API shim'i hakkında bilgi |
| `avua doctor` | Ortam teşhisi |

## 📦 Kurulum

```bash
pip install avua
