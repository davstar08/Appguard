"""Manual diagnostic: prints detailed AppLocker information.

Run `python test_applocker_details.py` on Windows. It only reads
information and changes nothing. (Pytest ignores it - it has no tests.)
"""

import subprocess


def run_command(command):

    try:
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                command
            ],
            capture_output=True,
            text=True,
            timeout=15
        )

    except (subprocess.TimeoutExpired, OSError) as error:
        print("Error:", error)
        return

    print(result.stdout.strip())

    if result.stderr.strip():
        print("Error:", result.stderr.strip())


def main():

    print("\n===== APPLOCKER SERVICE DETAILS =====\n")

    run_command(
        "Get-CimInstance Win32_Service -Filter "
        "\"Name='AppIDSvc'\" | "
        "Select-Object Name, State, StartMode | Format-List"
    )

    print("\n===== APPLOCKER POLICY STATUS =====\n")

    run_command(
        "Get-AppLockerPolicy -Effective -ErrorAction Continue | "
        "Select-Object -ExpandProperty RuleCollections | "
        "Select-Object CollectionType, EnforcementMode | Format-Table"
    )

    print("\n====================================\n")


if __name__ == "__main__":
    main()
