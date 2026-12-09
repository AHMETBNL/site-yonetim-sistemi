#!/usr/bin/env python
"""Django'nun yönetim görevleri için komut satırı yardımcı aracı."""
import os
import sys


def main():
    """Yönetim görevlerini çalıştırır."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Django içe aktarılamadı. Sanal ortamın aktif olduğundan ve "
            "requirements.txt bağımlılıklarının kurulduğundan emin olun."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
