function New-PrintMonitorTaskPrincipal {
    New-ScheduledTaskPrincipal -UserId 'S-1-5-19' -LogonType ServiceAccount -RunLevel Limited
}

function Assert-PrintMonitorCodeAcl([string[]]$Paths) {
    $broadWriters = @('S-1-1-0', 'S-1-5-4', 'S-1-5-11', 'S-1-5-19', 'S-1-5-32-545')
    $writeRights = [Security.AccessControl.FileSystemRights]::Write -bor
        [Security.AccessControl.FileSystemRights]::Delete -bor
        [Security.AccessControl.FileSystemRights]::DeleteSubdirectoriesAndFiles -bor
        [Security.AccessControl.FileSystemRights]::ChangePermissions -bor
        [Security.AccessControl.FileSystemRights]::TakeOwnership
    foreach ($path in $Paths) {
        $item = Get-Item -LiteralPath $path -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Caminho de codigo redirecionado: $path"
        }
        $acl = Get-Acl -LiteralPath $path
        foreach ($entry in $acl.GetAccessRules($true, $true, [Security.Principal.SecurityIdentifier])) {
            if ($entry.AccessControlType -eq 'Allow' -and
                $entry.IdentityReference.Value -in $broadWriters -and
                ($entry.FileSystemRights -band $writeRights)) {
                throw "Restrinja a gravacao do codigo e do executavel aos mantenedores: $path"
            }
        }
    }
}
