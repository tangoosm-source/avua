from pathlib import Path

def detect_source_type(path: Path) -> str:
    p = Path(path).resolve()
    if p.is_file():
        suf = p.suffix.lower()
        if suf == ".py":   return "python"
        if suf == ".js":   return "node"
        if suf == ".rb":   return "ruby"
        if suf == ".php":  return "php"
        if suf == ".pl":   return "perl"
        if suf in (".bat", ".cmd"): return "batch"
        if suf == ".ps1":  return "powershell"
        if suf == ".cs":   return "dotnet-single-cs"
        if suf == ".dll":  return "dotnet-assembly"
        if suf in (".sln", ".csproj"): return "dotnet-project"
        return "unknown"

    # dizin: .NET once (ozyinelemeli), sonra digerleri
    if list(p.glob("*.sln")) or list(p.rglob("*.sln")):
        return "dotnet-solution"
    if list(p.glob("*.csproj")) or list(p.rglob("*.csproj")):
        return "dotnet-project"
    if (p / "package.json").exists(): return "node"
    if (p / "Gemfile").exists():      return "ruby"
    if (p / "composer.json").exists(): return "php"
    if list(p.glob("*.py")):          return "python"
    if list(p.glob("*.js")):          return "node"
    if list(p.glob("*.bat")) or list(p.glob("*.cmd")): return "batch"
    if list(p.glob("*.ps1")):         return "powershell"
    return "unknown"
