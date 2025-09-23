#!/usr/bin/env python3
"""
Simple SDRplay API Test
Test basic API functions without complex operations
"""

import ctypes
import sys

def test_sdrplay_api():
    """Simple API test"""
    print("🔧 Testing SDRplay API...")

    try:
        # Load library
        sdrplay_lib = ctypes.cdll.LoadLibrary('/usr/local/lib/libsdrplay_api.dylib')
        print("✅ Library loaded")

        # Test API version
        sdrplay_lib.sdrplay_api_ApiVersion.restype = ctypes.c_float
        version = sdrplay_lib.sdrplay_api_ApiVersion()
        print(f"✅ API Version: {version}")

        # Test API Open
        sdrplay_lib.sdrplay_api_Open.restype = ctypes.c_uint
        result = sdrplay_lib.sdrplay_api_Open()
        print(f"✅ API Open result: {result}")

        if result == 0:
            print("✅ API opened successfully")

            # Close API
            sdrplay_lib.sdrplay_api_Close.restype = ctypes.c_uint
            close_result = sdrplay_lib.sdrplay_api_Close()
            print(f"✅ API Close result: {close_result}")
        else:
            print(f"❌ API Open failed with code: {result}")

        return True

    except Exception as e:
        print(f"❌ API test failed: {e}")
        return False

if __name__ == "__main__":
    test_sdrplay_api()