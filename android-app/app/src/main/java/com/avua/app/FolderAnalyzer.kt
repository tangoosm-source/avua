package com.avua.app

import android.content.Context
import android.net.Uri
import androidx.documentfile.provider.DocumentFile
import java.io.File
import java.io.InputStream

data class DetectedFile(
    val name: String,
    val path: String,
    val icon: String,
    val status: String,
    val isCompatible: Boolean,
    val fileType: String
)

object FolderAnalyzer {
    fun analyze(context: Context, uri: Uri): List<DetectedFile> {
        val root = DocumentFile.fromTreeUri(context, uri) ?: return emptyList()
        val results = mutableListOf<DetectedFile>()
        fun traverse(dir: DocumentFile) {
            for (file in dir.listFiles()) {
                if (file.isDirectory) traverse(file)
                else processFile(file.name ?: "", context, file.uri, results)
            }
        }
        traverse(root)
        return results.sortedByDescending { it.fileType == "plugin" }
    }

    fun analyzeLocal(rootDir: File): List<DetectedFile> {
        val results = mutableListOf<DetectedFile>()
        rootDir.walkTopDown().forEach { file ->
            if (file.isFile) processLocalFile(file.name, file, results)
        }
        return results.sortedByDescending { it.fileType == "plugin" }
    }

    private fun processFile(name: String, context: Context, uri: Uri, results: MutableList<DetectedFile>) {
        val ext = name.substringAfterLast('.', "").lowercase()
        val magic = getMagicBytes(context, uri)
        val path = uri.toString()
        when {
            name == "avua-plugin.json" -> results.add(DetectedFile(name, path, "🧩", "Avua Eklentisi", true, "plugin"))
            ext == "csproj" || ext == "sln" -> results.add(DetectedFile(name, path, "📦", ".NET Projesi", true, "dotnet"))
            ext == "exe" || magic == "MZ" -> results.add(DetectedFile(name, path, "🪟", "Windows EXE", true, "windows-exe"))
            ext == "dll" -> results.add(DetectedFile(name, path, "⚙️", ".NET Kütüphanesi", true, "dotnet"))
            magic == "ELF" -> results.add(DetectedFile(name, path, "🐧", "Linux Binary", true, "linux-x64"))
            ext == "py" || ext == "js" || ext == "bat" || ext == "sh" -> results.add(DetectedFile(name, path, "📜", "Script", true, "script"))
        }
    }

    private fun processLocalFile(name: String, file: File, results: MutableList<DetectedFile>) {
        val ext = name.substringAfterLast('.', "").lowercase()
        val path = file.absolutePath
        when {
            name == "avua-plugin.json" -> results.add(DetectedFile(name, path, "🧩", "Avua Eklentisi", true, "plugin"))
            ext == "csproj" || ext == "sln" -> results.add(DetectedFile(name, path, "📦", ".NET Projesi", true, "dotnet"))
            ext == "exe" -> results.add(DetectedFile(name, path, "🪟", "Windows EXE", true, "windows-exe"))
            ext == "dll" -> results.add(DetectedFile(name, path, "⚙️", ".NET Kütüphanesi", true, "dotnet"))
            ext == "py" || ext == "js" || ext == "bat" || ext == "sh" -> results.add(DetectedFile(name, path, "📜", "Script", true, "script"))
        }
    }

    private fun getMagicBytes(context: Context, uri: Uri): String {
        try {
            val input: InputStream = context.contentResolver.openInputStream(uri) ?: return ""
            val bytes = ByteArray(4)
            val read = input.read(bytes)
            input.close()
            if (read >= 2 && bytes[0] == 0x4D.toByte() && bytes[1] == 0x5A.toByte()) return "MZ"
            if (read >= 4 && bytes[0] == 0x7F.toByte() && bytes[1] == 0x45.toByte() && bytes[2] == 0x4C.toByte() && bytes[3] == 0x46.toByte()) return "ELF"
        } catch (e: Exception) { }
        return ""
    }
}
