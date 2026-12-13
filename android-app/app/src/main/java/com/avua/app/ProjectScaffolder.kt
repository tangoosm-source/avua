package com.avua.app

import android.content.Context
import java.io.File

object ProjectScaffolder {
    fun scaffold(context: Context, name: String, template: String): File {
        val safeName = name.replace(Regex("[^a-zA-Z0-9_-]"), "_")
        val baseDir = File(context.filesDir, "scaffolded_projects/$safeName")
        if (baseDir.exists()) baseDir.deleteRecursively()
        baseDir.mkdirs()

        when (template) {
            "dotnet-console" -> {
                File(baseDir, "App.csproj").writeText("""
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net8.0</TargetFramework>
  </PropertyGroup>
</Project>
""".trimIndent())
                File(baseDir, "Program.cs").writeText("""
using System;
class Program {
    static void Main() {
        Console.WriteLine("Merhaba, $name!");
    }
}
""".trimIndent())
                File(baseDir, "avua-plugin.json").writeText("""
{"name": "$name", "type": "dotnet", "executable": "App.dll"}
""".trimIndent())
            }
            "python" -> {
                File(baseDir, "main.py").writeText("""
print("Merhaba, $name!")
""".trimIndent())
                File(baseDir, "avua-plugin.json").writeText("""
{"name": "$name", "type": "script", "executable": "main.py"}
""".trimIndent())
            }
            "hex" -> {
                File(baseDir, "payload.hex").writeText("e0031faaa80b80d2010000d4")
                File(baseDir, "avua-plugin.json").writeText("""
{"name": "$name", "type": "hex", "executable": "payload.hex"}
""".trimIndent())
            }
            "assembly" -> {
                File(baseDir, "program.s").writeText("""
.global _start
.section .text
_start:
    mov x0, #1
    adr x1, msg
    mov x2, #15
    mov x8, #64
    svc #0
    mov x0, #0
    mov x8, #93
    svc #0
.section .data
msg:
    .ascii "Merhaba Mobil\\n"
""".trimIndent())
                File(baseDir, "avua-plugin.json").writeText("""
{"name": "$name", "type": "assembly", "executable": "program.s"}
""".trimIndent())
            }
        }
        return baseDir
    }
}
