import urllib.request
import json
import time

BASE_URL = "http://127.0.0.1:8000/platform"

def req(path, method="GET", data=None):
    url = f"{BASE_URL}{path}"
    headers = {"Content-Type": "application/json"}
    if data:
        body = json.dumps(data).encode("utf-8")
    else:
        body = None
    
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request) as response:
            res_body = response.read().decode("utf-8")
            if res_body:
                return json.loads(res_body)
            return {}
    except urllib.error.HTTPError as e:
        print(f"Error {e.code}: {e.read().decode('utf-8')}")
        raise

def run_test():
    print("Waiting for server...")
    time.sleep(2)
    
    print("1. Creating Module 'TestModule'...")
    try:
        mod = req("/modules/", "POST", {"name": "TestModule", "description": "A test module"})
        print(f"Created Module: {mod}")
    except Exception as e:
        # If it exists (unique constraint), try to proceed or just fail
        print(f"Module creation failed (maybe exists?): {e}")

    print("\n2. Creating Field 'title'...")
    try:
        field = req("/modules/TestModule/fields/", "POST", {
            "name": "title",
            "type": "text",
            "required": True
        })
        print(f"Created Field: {field}")
    except Exception as e:
         print(f"Field creation failed: {e}")

    print("\n3. Creating Record...")
    try:
        rec = req("/records/TestModule/", "POST", {
            "title": "Hello World"
        })
        print(f"Created Record: {rec}")
    except Exception as e:
        print(f"Record creation failed: {e}")

    print("\n4. Creating Layout 'Default Layout'...")
    try:
        layout = req("/modules/TestModule/layouts/", "POST", {
            "name": "Default Layout",
            "description": "Main layout",
            "is_default": True
        })
        print(f"Created Layout: {layout}")
    except Exception as e:
        print(f"Layout creation failed: {e}")

    print("\n5. Listing Layouts...")
    try:
        layouts = req("/modules/TestModule/layouts/")
        print(f"Layouts: {layouts}")
    except Exception as e:
        print(f"List layouts failed: {e}")

    print("\n6. Creating Picklist Field 'status'...")
    try:
        field = req("/modules/TestModule/fields/", "POST", {
            "name": "status",
            "type": "select",
            "required": False,
            "metadata": {"options": []} # Validators require 'options' metadata for select? check validators.py
            # validators.py: if field_type in ['select', 'multiselect']: if 'options' not in metadata...
            # But here we are using the PicklistService to add options *after*?
            # Or does 'options' in metadata define hardcoded options vs dynamic picklists?
            # The validator checks: if 'options' not in metadata or not isinstance(metadata['options'], list) or len(metadata['options']) == 0
            # This suggests the validator enforces 'options' at creation time.
            # But PicklistService is for managing options via API?
            # Usually PicklistService backs dynamic options.
            # If default validator enforces static options, I might need to provide dummy options or fix validator logic.
            # Let's provide dummy option to pass validator.
        })
        print(f"Created Picklist Field: {field}")
    except Exception as e:
         print(f"Picklist Field creation failed: {e}")

    print("\n7. Creating Picklist Options...")
    try:
        # We need to know the field name, which is 'status'
        opt1 = req("/modules/TestModule/fields/status/picklists/", "POST", {
            "value": "Draft",
            "display_order": 1
        })
        print(f"Created Picklist Option 1: {opt1}")
        
        opt2 = req("/modules/TestModule/fields/status/picklists/", "POST", {
            "value": "Published",
            "display_order": 2
        })
        print(f"Created Picklist Option 2: {opt2}")
    except Exception as e:
        print(f"Picklist option creation failed: {e}")

    print("\n8. Listing Picklist Options...")
    try:
        opts = req("/modules/TestModule/fields/status/picklists/")
        print(f"Picklist Options: {opts}")
    except Exception as e:
        print(f"List picklists failed: {e}")

    print("\n9. Listing Records...")
    try:
        recs = req("/records/TestModule/")
        print(f"Records: {recs}")
    except Exception as e:
        print(f"List records failed: {e}")

if __name__ == "__main__":
    run_test()
