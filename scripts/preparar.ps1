#requires -Version 5.1
param([ValidateSet('academia', 'esencial')][string] $Modo)

$ErrorActionPreference = 'Stop'
$root = [IO.DirectoryInfo]::new($PSScriptRoot).Parent
$tar = Join-Path $env:SystemRoot 'System32\tar.exe'
$python = @{
    Name = 'Python 3.12.16'
    Folder = 'python'
    Source = 'python'
    Url = 'https://github.com/astral-sh/python-build-standalone/releases/download/20261211/cpython-3.12.16%2B20261211-x86_64-pc-windows-msvc-install_only.tar.gz'
    SHA256 = 'f9dad5bbd14035202bf9598e2032ac15d3036b6ab3e1acaaa13d3f9986168b82'
    Tree = 'afc780bdee03cab1ac45ae66d6634172410266678cedda819316c469be3882a3'
}
$node = @{
    Name = 'Node.js 26.15.0 con npm 11.21.3'
    Folder = 'node'
    Source = 'node-v26.15.0-win-x64'
    Url = 'https://nodejs.org/dist/v26.15.0/node-v26.15.0-win-x64.zip'
    SHA256 = '879421a4c4fc4c77a55c8e12ac1e1dadb3c4d4a52292d89d86a853468ba97f53'
    Tree = '3a9253f12be8b520ae063f992bde27e063ac45cc00ef5842b76eadef0c13d0dc'
}

function Assert-Directory($Entry) {
    if ($Entry -isnot [IO.DirectoryInfo] -or ($Entry.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Se requiere una carpeta local sin enlaces ni uniones.'
    }
}

function Get-LocalDirectory([IO.DirectoryInfo] $Parent, [string] $Name) {
    $entries = $Parent.GetFileSystemInfos($Name)
    if ($entries.Count -eq 0) { return $Parent.CreateSubdirectory($Name) }
    Assert-Directory $entries[0]
    return $entries[0]
}

# Huella de nombres y contenidos. Se ordena con comparacion ordinal, sin depender del idioma.
function Get-TreeDigest([string] $Path) {
    $pending = [Collections.Generic.Stack[IO.DirectoryInfo]]::new()
    $pending.Push([IO.DirectoryInfo]::new($Path))
    $lines = [Collections.Generic.List[string]]::new()
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        while ($pending.Count) {
            foreach ($entry in $pending.Pop().GetFileSystemInfos()) {
                if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                    throw 'Hay enlaces dentro de las herramientas. Usa una carpeta local nueva.'
                }
                $name = $entry.FullName.Substring($Path.Length + 1)
                if ($entry -is [IO.DirectoryInfo]) {
                    $pending.Push($entry)
                    $lines.Add("$name/")
                } else {
                    $stream = $entry.OpenRead()
                    try { $hash = [Convert]::ToBase64String($sha.ComputeHash($stream)) }
                    finally { $stream.Dispose() }
                    $lines.Add("$name $hash")
                }
            }
        }
        $lines.Sort([StringComparer]::Ordinal)
        $data = [Text.Encoding]::UTF8.GetBytes([string]::Join([char]10, $lines.ToArray()))
        return [BitConverter]::ToString($sha.ComputeHash($data)).Replace('-', '')
    } finally { $sha.Dispose() }
}

function Install-Tool($Tool, [IO.DirectoryInfo] $Tools) {
    if (![IO.File]::Exists($tar)) { throw 'Falta tar.exe de Windows. Revisa los requisitos.' }
    $stage = $Tools.Parent.CreateSubdirectory([IO.Path]::GetRandomFileName())
    Assert-Directory $stage
    $env:TEMP = $env:TMP = $stage.FullName
    $file = Join-Path $stage.FullName 'paquete'
    Write-Host "Descargando $($Tool.Name) en .local desde $(([uri]$Tool.Url).Host)..."
    $client = [Net.WebClient]::new()
    try {
        $client.DownloadFile($Tool.Url, $file)
    } catch {
        throw "Fallo la descarga de $($Tool.Name). Revisa la conexion, el proxy y el espacio disponible."
    } finally { $client.Dispose() }

    Write-Host 'Verificando SHA-256 y extrayendo los archivos...'
    $stream = [IO.File]::OpenRead($file)
    try {
        if ((Get-FileHash -InputStream $stream -Algorithm SHA256).Hash -ne $Tool.SHA256) {
            throw "SHA-256 incorrecto para $($Tool.Name). Se cancelo la extraccion."
        }
        Push-Location -LiteralPath $stage.FullName
        try {
            $env:TAR_OPTIONS = $null
            & $tar -xf paquete
            if ($LASTEXITCODE -ne 0) { throw "No se pudo extraer $($Tool.Name). Usa una ruta mas corta." }
        } finally { Pop-Location }
    } finally { $stream.Dispose() }

    $source = Join-Path $stage.FullName $Tool.Source
    Assert-Directory ([IO.DirectoryInfo]::new($source))
    if ((Get-TreeDigest $source) -ne $Tool.Tree) {
        throw "Contenido de $($Tool.Name) incompleto o alterado. Se cancelo la preparacion."
    }
    [IO.Directory]::Move($source, (Join-Path $Tools.FullName $Tool.Folder))
    [IO.File]::Delete($file)
    [IO.Directory]::Delete($stage.FullName)
    Write-Host "$($Tool.Name) listo."
}

try {
    Write-Host 'SOC-L   /   Requisitos locales para Windows x64'
    if (!$Modo) {
        Write-Host '  1   Academia   - Python'
        Write-Host '  2   Essential  - Python y Node.js con npm'
        Write-Host 'Las herramientas faltantes se descargan en .local. No se inicia el laboratorio.'
        Write-Host '  3   Asistente grafico - todos los perfiles, incluido el aula profesional'
        switch (Read-Host 'Elegi 1, 2 o 3') {
            '3' { exit 11 }
            '1' { $Modo = 'academia' }
            '2' { $Modo = 'esencial' }
            default { throw 'Opcion no valida. No se prepararon herramientas.' }
        }
    }

    if (![Environment]::Is64BitProcess -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64' -or
        $root.FullName -notmatch '^[A-Za-z]:\\' -or [IO.DriveInfo]::new($root.Root.Name).DriveType -ne 'Fixed') {
        throw 'Usa Windows x64 y una carpeta con escritura en un disco local fijo.'
    }
    for ($dir = [IO.DirectoryInfo]::new($PSScriptRoot); $dir; $dir = $dir.Parent) {
        Assert-Directory $dir
    }
    if ([IO.File]::GetAttributes($PSCommandPath) -band [IO.FileAttributes]::ReparsePoint) {
        throw 'Usa una copia local del script, sin enlaces.'
    }
    $tools = Get-LocalDirectory (Get-LocalDirectory $root '.local') 'herramientas'
    $required = @($python)
    if ($Modo -eq 'esencial') { $required += $node }
    $missing = @()
    foreach ($tool in $required) {
        $entries = $tools.GetFileSystemInfos($tool.Folder)
        if (!$entries.Count) { $missing += $tool; continue }
        Assert-Directory $entries[0]
        Write-Host "Comprobando $($tool.Name) local..."
        if ((Get-TreeDigest $entries[0].FullName) -ne $tool.Tree) {
            throw "La carpeta $($tool.Folder) no coincide con la version prevista. Se conserva. Usa una copia nueva de SOC-L."
        }
    }
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    foreach ($tool in $missing) { Install-Tool $tool $tools }
    if ($Modo -eq 'academia') { Write-Host 'Requisitos listos. Abri Comprobar.cmd y luego SOC-L.cmd para estudiar.' }
    else { Write-Host 'Requisitos listos. Abri Comprobar.cmd y luego Instalar.cmd para instalar Essential.' }
} catch {
    [Console]::Error.WriteLine("Preparacion interrumpida. $($_.Exception.Message)")
    exit 3
}
