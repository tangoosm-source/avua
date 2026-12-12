package com.avua.app

import android.content.Context
import android.net.Uri
import androidx.documentfile.provider.DocumentFile
import java.io.File

data class DetectedFile(
    val name: String,
    val path: String,
    val icon: String,
    val status: String,
    val isCompatible: Boolean
)

object FolderAnalyzer {
    fun analyze(context: Context, uri: Uri): List<DetectedFile> {
        val root = DocumentFile.fromTreeUri(context, uri) ?: return emptyList()
        val results = mutableListOf<DetectedFile>()

        fun traverse(dir: DocumentFile) {
            for (file in dir.listFiles()) {
                if (file.isDirectory) {
                    traverse(file)
                } else {
                    val name = file.name ?: continue
                    val ext = name.substringAfterLast('.', "").lowercase()
                    val path = file.uri.toString()

                    when (ext) {
                        "csproj", "sln" -> results.add(DetectedFile(name, path, "📦", ".NET Projesi (Mobil Uyumlu ✅)", true))
                        "exe", "dll" -> results.add(DetectedFile(name, path, "⚙️", "Windows Binary (Uyarlanacak ⚠️)", true))
                        "bat", "cmd" -> results.add(DetectedFile(name, path, "📜", "Batch Script (Bash'e Çevrilecek ✅)", true))
                        "ps1" -> results.add(DetectedFile(name, path, "💻", "PowerShell (Kısmi Çeviri ✅)", true))
                        "py" -> results.add(DetectedFile(name, path, "🐍", "Python Script (Mobil Uyumlu ✅)", true))
                        "js", "rb", "php" -> results.add(DetectedFile(name, path, "📜", "${ext.uppercase()} Script (Mobil Uyumlu ✅)", true))
                        "wpf", "xaml" -> results.add(DetectedFile(name, path, "🪟", "Windows GUI (Desteklenmiyor ❌)", false))
                    }
                }
            }
        }
        traverse(root)
        return results
    }
}
