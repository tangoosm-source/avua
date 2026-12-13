package com.avua.app

import java.io.File
import java.security.MessageDigest

object ProjectHasher {
    fun normalizePath(path: String): String {
        var p = path.replace("\\", "/")
        if (p.length >= 2 && p[1] == ':') p = p.substring(2)
        return p.trimStart('/').lowercase()
    }

    fun generateProjectId(rootDir: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        val fileList = mutableListOf<String>()
        rootDir.walkTopDown().forEach { file ->
            if (file.isFile) {
                val relativePath = file.relativeTo(rootDir).path
                val normalizedPath = normalizePath(relativePath)
                fileList.add("$normalizedPath|${file.length()}")
            }
        }
        fileList.sort()
        val combinedString = fileList.joinToString(separator = "\n")
        val hashBytes = digest.digest(combinedString.toByteArray(Charsets.UTF_8))
        return hashBytes.joinToString("") { "%02x".format(it) }
    }
}
