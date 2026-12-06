
import json

from windows_manager import ps_quote, run_powershell


_LIST_SCRIPT = r"""
$results = New-Object System.Collections.ArrayList

Get-StartApps | Where-Object { $_.AppID -match '!' } | ForEach-Object {

    $name = $_.Name
    $appId = $_.AppID
    $logo = $null

    try {
        $sep = $appId.IndexOf('!')
        $pfn = $appId.Substring(0, $sep)
        # Get-AppxPackage's own -PackageFamilyName filter is unreliable
        # on some Windows builds (it can return nothing for a package
        # that is genuinely installed), so the family name is matched
        # by hand against the full, unfiltered list instead.
        $pkg = Get-AppxPackage | Where-Object { $_.PackageFamilyName -eq $pfn } |
            Select-Object -First 1

        if ($pkg) {
            $manifestPath = Join-Path $pkg.InstallLocation 'AppxManifest.xml'

            if (Test-Path $manifestPath) {
                [xml]$manifest = Get-Content $manifestPath -Raw

                $visual = $manifest.Package.Applications.Application.VisualElements |
                    Select-Object -First 1

                $logoRel = $null

                if ($visual) {
                    $logoRel = $visual.Square150x150Logo
                    if (-not $logoRel) { $logoRel = $visual.Square44x44Logo }
                }

                if (-not $logoRel) {
                    $logoRel = $manifest.Package.Properties.Logo
                }

                if ($logoRel) {
                    $logoDirRel = Split-Path $logoRel -Parent

                    if ([string]::IsNullOrEmpty($logoDirRel)) {
                        $logoDir = $pkg.InstallLocation
                    } else {
                        $logoDir = Join-Path $pkg.InstallLocation $logoDirRel
                    }

                    $logoBase = [System.IO.Path]::GetFileNameWithoutExtension($logoRel)
                    $logoExt = [System.IO.Path]::GetExtension($logoRel)

                    # The manifest names a base file like Logo.png, but
                    # Windows actually ships scale/size variants such
                    # as Logo.scale-200.png - take the largest match.
                    $candidate = Get-ChildItem -Path $logoDir -Filter "$logoBase*$logoExt" -ErrorAction SilentlyContinue |
                        Sort-Object Length -Descending |
                        Select-Object -First 1

                    if ($candidate) { $logo = $candidate.FullName }
                }
            }
        }
    } catch {
        $logo = $null
    }

    [void]$results.Add([PSCustomObject]@{ Name = $name; AppID = $appId; Logo = $logo })
}

@($results) | ConvertTo-Json -Compress
"""


def list_store_apps():
    """Return [{"name", "app_id", "logo"}, ...] for installed Store apps.

    Only entries whose AppID is a packaged AppUserModelID (it contains
    "!") are included. Get-StartApps also lists ordinary desktop
    shortcuts, which the regular "+ Add Application" button already
    handles by browsing to the .exe directly.

    "logo" is a local file path to an icon image, or None when one
    could not be found - callers should fall back to a generic icon
    in that case rather than treating it as an error.
    """

    output = run_powershell(_LIST_SCRIPT, timeout=30)

    if not output:
        return []

    try:
        data = json.loads(output)

    except json.JSONDecodeError:
        return []

    if data is None:
        return []

    if isinstance(data, dict):
        data = [data]

    apps = []

    for entry in data:

        if not isinstance(entry, dict):
            continue

        name = entry.get("Name")
        app_id = entry.get("AppID")
        logo = entry.get("Logo")

        if isinstance(name, str) and isinstance(app_id, str):
            apps.append({
                "name": name,
                "app_id": app_id,
                "logo": logo if isinstance(logo, str) else None
            })

    return apps


def resolve_executable(app_id):
    """Find the real .exe file behind a Store app's AppUserModelID.

    Returns (path, None) on success, or (None, reason) when it could
    not be resolved - for example because the app has no traditional
    executable (some pure UWP apps are like this) or the package could
    not be found.
    """

    if "!" not in app_id:
        return None, "This does not look like a Microsoft Store app."

    family_name, _, app_part = app_id.partition("!")

    script = f"""
        # Get-AppxPackage's own -PackageFamilyName filter is unreliable
        # on some Windows builds, so it is matched by hand instead.
        $pkg = Get-AppxPackage | Where-Object {{ $_.PackageFamilyName -eq {ps_quote(family_name)} }} |
            Select-Object -First 1

        if (-not $pkg) {{
            ConvertTo-Json @{{ error = 'The app package could not be found.' }}
            exit
        }}

        $manifestPath = Join-Path $pkg.InstallLocation 'AppxManifest.xml'

        if (-not (Test-Path $manifestPath)) {{
            ConvertTo-Json @{{ error = "The app's manifest file could not be found." }}
            exit
        }}

        [xml]$manifest = Get-Content $manifestPath -Raw

        $apps = @($manifest.Package.Applications.Application)
        $app = $apps | Where-Object {{ $_.Id -eq {ps_quote(app_part)} }} |
            Select-Object -First 1

        if (-not $app) {{
            $app = $apps | Select-Object -First 1
        }}

        if (-not $app -or -not $app.Executable) {{
            ConvertTo-Json @{{ error = 'This app has no separate executable file AppGuard can watch for.' }}
            exit
        }}

        $exePath = Join-Path $pkg.InstallLocation $app.Executable
        ConvertTo-Json @{{ path = $exePath }}
    """

    output = run_powershell(script)

    if not output:
        return None, "Windows PowerShell could not be reached."

    try:
        result = json.loads(output)

    except json.JSONDecodeError:
        return None, "Could not understand Windows' response."

    if not isinstance(result, dict):
        return None, "Could not understand Windows' response."

    if "path" in result:
        return result["path"], None

    return None, result.get("error", "Unknown error.")