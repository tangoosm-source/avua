package com.avua.app

import android.content.Context
import java.io.File
import java.io.FileOutputStream

object RuntimeManager {
    fun prepareRuntime(context: Context): File {
        val runtimeDir = File(context.filesDir, "dotnet_runtime")
        if (!runtimeDir.exists()) {
            runtimeDir.mkdirs()
            copyAssets(context, "runtime", runtimeDir)
            makeExecutable(runtimeDir)
        }
        return runtimeDir
    }

    private fun copyAssets(context: Context, path: String, dest: File) {
        val assets = context.assets.list(path) ?: return
        if (assets.isEmpty()) {
            // Dosya
            val file = File(dest, path.substringAfterLast('/'))
            context.assets.open(path).use { input ->
                FileOutputStream(file).use { output -> input.copyTo(output) }
            }
        } else {
            // Klasör
            for (asset in assets) {
                val newDest = File(dest, asset)
                if (context.assets.list("$path/$asset")?.isNotEmpty() == true) {
                    newDest.mkdirs()
                }
                copyAssets(context, "$path/$asset", newDest)
            }
        }
    }

    private fun makeExecutable(dir: File) {
        dir.listFiles()?.forEach { f ->
            if (f.isDirectory) makeExecutable(f)
            else {
                // Tüm .so ve uzantısız (apphost, dotnet) dosyaları çalıştırılabilir yap
                if (f.name.endsWith(".so") || !f.name.contains(".")) {
                    f.setExecutable(true)
                }
            }
        }
    }
}
