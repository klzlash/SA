"""
Simple Flask runner - 确保导入最新模块
"""
import sys
import os

# 确保先清除缓存
if 'services' in sys.modules:
    del sys.modules['services']
if 'services.data_fetcher' in sys.modules:
    del sys.modules['services.data_fetcher']

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)