"""One-off diagnostic for why Get-AppxPackage isn't finding anything.

Run `python diagnose_appx.py` on Windows and paste the output back.
Not part of the test suite - delete it once this is sorted out.
"""

from windows_manager import run_powershell


CHECKS = [
    ("PowerShell version", "$PSVersionTable.PSVersion.ToString()"),
    ("Is this a 64-bit process?", "[Environment]::Is64BitProcess"),
    (
        "Total packages Get-AppxPackage can see",
        "@(Get-AppxPackage).Count"
    ),
    (
        "Calculator by exact PackageFamilyName",
        "Get-AppxPackage -PackageFamilyName "
        "'Microsoft.WindowsCalculator_8wekyb3d8bbwe' | "
        "ConvertTo-Json -Compress"
    ),
    (
        "Calculator by name search instead",
        "Get-AppxPackage -Name '*Calculator*' | "
        "Select-Object Name, PackageFamilyName | "
        "ConvertTo-Json -Compress"
    ),
    (
        "Appx module location",
        "(Get-Module -ListAvailable Appx | "
        "Select-Object -First 1).Path"
    ),
]


if __name__ == "__main__":

    print("\n===== APPX DIAGNOSTIC =====\n")

    for label, command in CHECKS:

        result = run_powershell(command, timeout=20)

        print(f"{label}:")
        print(f"  {result!r}")
        print()

    print("============================\n")