package com.avua.app

import android.content.Context
import java.io.File
import java.io.FileOutputStream

object RuntimeManager {
    fun prepareRuntime(context: Context): File {
        val runtimeDir = File(context.filesDir, "avua_engine")
        // Eğer klasör yoksa veya güncellendiyse baştan çıkar
        if (!runtimeDir.exists()) {
            runtimeDir.mkdirs()
            copyAssets(context, "", runtimeDir)
            makeExecutable(runtimeDir)
        }
        return runtimeDir
    }

    private fun copyAssets(context: Context, path: String, destDir: File) {
        val assets = context.assets.list(path) ?: return
        if (assets.isEmpty() && path.isNotEmpty()) {
            // Tek bir dosya
            val file = File(destDir, path.substringAfterLast('/'))
            context.assets.open(path).use { input ->
                FileOutputStream(file).use { output -> input.copyTo(output) }
            }
        } else {
            // Klasör
            for (asset in assets) {
                val currentPath = if (path.isEmpty()) asset else "$path/$asset"
                val newDest = File(destDir, asset)
                
                if (context.assets.list(currentPath)?.isNotEmpty() == true) {
                    newDest.mkdirs()
                    copyAssets(context, currentPath, newDest)
                } else {
                    val file = File(destDir, asset)
                    context.assets.open(currentPath).use { input ->
                        FileOutputStream(file).use { output -> input.copyTo(output) }
                    }
                }
            }
        }
    }

    private fun makeExecutable(dir: File) {
        dir.listFiles()?.forEach { f ->
            if (f.isDirectory) makeExecutable(f)
            else {
                // Box64, .so kütüphaneleri, clang, ld ve uzantısız dosyaları çalıştırılabilir yap
                if (f.name.endsWith(".so") || !f.name.contains(".") || f.name == "clang" || f.name == "ld") {
                    f.setExecutable(true)
                }
            }
        }
    }
}
