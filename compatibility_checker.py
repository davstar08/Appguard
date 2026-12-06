"""Checks whether this PC can use AppLocker, and what state it is in.

These checks only *read* information. They never change any setting.
"""

import platform

from windows_manager import (
    get_windows_build,
    get_windows_family,
    run_powershell
)


UNABLE = "Unable to detect"


def _query(command, empty_text=UNABLE):
    """Run PowerShell and return its output, or a readable fallback."""

    output = run_powershell(command)

    return output if output else empty_text


def check_windows():
    return get_windows_family()


def check_applocker_service():

    return _query(
        "(Get-Service -Name AppIDSvc -ErrorAction Stop).Status"
    )


def check_applocker_command():

    return _query(
        "if (Get-Command Get-AppLockerPolicy -ErrorAction SilentlyContinue) "
        "{ 'Available' } else { 'Unavailable' }"
    )


def check_applocker_policy():

    return _query(
        """
        $policy = Get-AppLockerPolicy -Effective

        if ($null -eq $policy.RuleCollections) {
            'No rule collections found'
        }
        else {
            $policy.RuleCollections | ForEach-Object {
                "$($_.CollectionType): $($_.EnforcementMode)"
            }
        }
        """,
        empty_text="No policy information returned"
    )


def get_compatibility_report():

    build = get_windows_build()

    return {
        "Windows Version": check_windows(),
        "Build Number": str(build) if build is not None else UNABLE,
        "Architecture": platform.machine(),
        "AppLocker Service": check_applocker_service(),
        "AppLocker PowerShell Command": check_applocker_command(),
        "AppLocker Policy": check_applocker_policy()
    }


def get_support_status():

    windows_version = check_windows()
    build = get_windows_build()

    if windows_version not in ("Windows 10", "Windows 11"):
        return {
            "status": "Unsupported",
            "message": "AppGuard requires Windows 10 or Windows 11."
        }

    if windows_version == "Windows 10" and build < 19041:
        return {
            "status": "Limited",
            "message": (
                "This Windows 10 build needs additional "
                "compatibility checks."
            )
        }

    return {
        "status": "Supported",
        "message": (
            "Windows version detected. Protection features "
            "require separate validation."
        )
    }
