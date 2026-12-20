
import sys
import subprocess


TEST_MODULES = [
    # Authentication
    "backend.auth.test_auth",

    # Reporter
    "backend.functions.reports.test_reports",

    # Shelter and collection centre requests
    "backend.functions.shelter_requests.test_shelter_requests",

    # Collection centre inventory
    "backend.functions.inventory.test_inventory",

    # Volunteer
    "backend.functions.volunteer.test_volunteer",
    "backend.functions.volunteer.test_volunteer_location",
    "backend.functions.deliveries.test_delivery_view",

    # Database operations
    "backend.database.operations.test_allocation",
    "backend.database.test_repositories",
]


def run_all_tests():
    passed = []
    failed = []

    print("\n" + "=" * 65)
    print("             WARMCONNECT - BACKEND TEST SUITE")
    print("=" * 65)

    for module in TEST_MODULES:
        print("\n" + "-" * 65)
        print(f"RUNNING: {module}")
        print("-" * 65, flush=True)

        result = subprocess.run(
            [sys.executable, "-m", module],
            check=False,
        )

        if result.returncode == 0:
            passed.append(module)
            print(f"\nRESULT: PASS - {module}")
        else:
            failed.append(module)
            print(f"\nRESULT: FAIL - {module}")

    print("\n" + "=" * 65)
    print("                    TEST SUMMARY")
    print("=" * 65)

    print(f"Test modules: {len(TEST_MODULES)}")
    print(f"Passed: {len(passed)}")
    print(f"Failed: {len(failed)}")

    if failed:
        print("\nFailed modules:")
        for module in failed:
            print(f"  - {module}")

        print("\nBACKEND TEST SUITE FAILED.")
    else:
        print("\nALL BACKEND TEST MODULES PASSED!")

    print("=" * 65)

    return len(failed) == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
