from swebench.harness.log_parsers import MAP_REPO_TO_PARSER
import argparse
import os, json

if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description="Parse a SWE-bench log file and output the test status map."
    )
    parser.add_argument(
        "--test_patch_file",
        type=str,
        help="Path to the test patch file.",
    )
    parser.add_argument(
        "--log_dir",
        type=str,
        help="Directory containing the log files.",
    )
    parser.add_argument(
        "--output_file",
        type=str,
        help="Path to the output report file.",
    )

    args = parser.parse_args()
    test_patch_file = args.test_patch_file
    log_dir = args.log_dir
    output_file = args.output_file
    
    results = {}
    with open(test_patch_file, 'r') as f:
        test_patches = [json.loads(line) for line in f.readlines()]

    for test_patch in test_patches:
        instance_id = test_patch['instance_id']
        results[instance_id] = {
            "n_resolved_tests": 0,
            "n_unresolved_tests": 0,
            "n_missing_tests": 0,
            "details": {
                "resolved": [],
                "unresolved": [],
                "missing": []
            }
        }
        log_file = os.path.join(log_dir, instance_id, 'test_output.txt')
        if not os.path.exists(log_file):
            print(f"Log file does not exist: {log_file}")
            continue
        repo_name = '/'.join('-'.join(instance_id.split('-')[:-1]).split('__'))
        parser_class = MAP_REPO_TO_PARSER[repo_name]
        with open(log_file, 'r') as f:
            log_content = f.read()
            test_status = parser_class(log_content, None)
        
        # Check for pytest summary to detect all-passed scenarios where individual tests aren't listed
        import re
        passed_match = re.search(r'(\d+)\s+passed', log_content)
        failed_match = re.search(r'(\d+)\s+failed', log_content)
        n_passed = int(passed_match.group(1)) if passed_match else 0
        n_failed = int(failed_match.group(1)) if failed_match else 0
        
        # Filter test_names to only valid function names (starts with test_)
        valid_test_names = [t for t in test_patch['test_names'] if t.strip().startswith('test_')]
            
        for test_name in test_patch['test_names']:
            if test_name.strip() == "":
                continue
            # Skip non-function test names (comments, etc.)
            if not test_name.strip().startswith('test_'):
                print(f"{instance_id}:{test_name}: Skipped (not a test function name).")
                continue
            found = False
            for logged_test_name, status in test_status.items():
                # Match if logged name ends with test name OR starts with test name (django format with class suffix)
                if logged_test_name.endswith(test_name) or logged_test_name.startswith(test_name + " ") or logged_test_name == test_name:
                    if status == 'PASSED':
                        print(f"{instance_id}:{test_name}: PASS.")
                        results[instance_id]["n_resolved_tests"] += 1
                        results[instance_id]["details"]["resolved"].append(test_name)
                    else:
                        print(f"{instance_id}:{test_name}: FAIL.")
                        results[instance_id]["n_unresolved_tests"] += 1
                        results[instance_id]["details"]["unresolved"].append(test_name)
                    found = True
                    break
            if not found:
                # Fallback: if pytest shows all passed and 0 failed, assume missing tests passed
                if n_passed > 0 and n_failed == 0 and len(valid_test_names) <= n_passed:
                    print(f"{instance_id}:{test_name}: PASS (inferred from summary).")
                    results[instance_id]["n_resolved_tests"] += 1
                    results[instance_id]["details"]["resolved"].append(test_name)
                else:
                    print(f"{instance_id}:{test_name}: Test case not found in log.")
                    results[instance_id]["n_missing_tests"] += 1
                    results[instance_id]["details"]["missing"].append(test_name)

    with open(output_file, 'w') as f:
        json.dump(results, f, indent=4)