package com.avua.app

import android.content.Context
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.documentfile.provider.DocumentFile
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            MaterialTheme {
                Surface(modifier = Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
                    AvuaApp()
                }
            }
        }
    }
}

@Composable
fun AvuaApp() {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    
    var files by remember { mutableStateOf<List<DetectedFile>>(emptyList()) }
    var isAnalyzing by remember { mutableStateOf(false) }
    var isRunning by remember { mutableStateOf(false) }
    var outputLog by remember { mutableStateOf("Sistem hazır. Lütfen bir klasör seçin.") }
    var selectedUri by remember { mutableStateOf<Uri?>(null) }

    val folderPicker = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.OpenDocumentTree()
    ) { uri ->
        uri?.let {
            selectedUri = it
            isAnalyzing = true
            outputLog = "Klasör analiz ediliyor...\n"
            files = emptyList()
            
            scope.launch(Dispatchers.IO) {
                try {
                    val result = FolderAnalyzer.analyze(context, it)
                    withContext(Dispatchers.Main) {
                        files = result
                        isAnalyzing = false
                        outputLog += if (result.isEmpty()) {
                            "Uyarı: Desteklenen dosya bulunamadı.\n"
                        } else {
                            "${result.size} adet desteklenen dosya bulundu.\n"
                        }
                    }
                } catch (e: Exception) {
                    withContext(Dispatchers.Main) {
                        isAnalyzing = false
                        outputLog = "Analiz Hatası: ${e.message}"
                    }
                }
            }
        }
    }

    Column(
        modifier = Modifier.fillMaxSize().padding(16.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Text("Avua Mobile", fontSize = 28.sp, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary)
        
        Spacer(modifier = Modifier.height(8.dp))

        Button(
            onClick = { folderPicker.launch(null) },
            modifier = Modifier.fillMaxWidth().height(56.dp),
            shape = RoundedCornerShape(12.dp)
        ) {
            Text("📁 Klasör Seç ve Analiz Et", fontSize = 16.sp)
        }

        Spacer(modifier = Modifier.height(8.dp))

        if (isAnalyzing) {
            CircularProgressIndicator()
        }

        LazyColumn(modifier = Modifier.weight(1f)) {
            items(files) { file ->
                Card(modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
                    Row(modifier = Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text(text = file.icon, fontSize = 24.sp)
                        Spacer(modifier = Modifier.width(12.dp))
                        Column {
                            Text(text = file.name, fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                            Text(text = file.status, color = if (file.isCompatible) Color(0xFF2E7D32) else Color(0xFFC62828), fontSize = 12.sp)
                        }
                    }
                }
            }
        }

        Card(
            modifier = Modifier.fillMaxWidth().height(160.dp).padding(vertical = 8.dp),
            colors = CardDefaults.cardColors(containerColor = Color.Black)
        ) {
            LazyColumn(modifier = Modifier.padding(8.dp)) {
                item { 
                    Text(text = outputLog, color = Color.Green, fontSize = 12.sp, fontFamily = FontFamily.Monospace) 
                }
            }
        }

        Button(
            onClick = {
                val uri = selectedUri ?: return@Button
                isRunning = true
                outputLog = "Başlatılıyor...\n"
                scope.launch(Dispatchers.IO) {
                    val log = runProject(context, uri)
                    withContext(Dispatchers.Main) {
                        outputLog += log
                        isRunning = false
                    }
                }
            },
            enabled = !isRunning && selectedUri != null,
            modifier = Modifier.fillMaxWidth().height(56.dp),
            colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF2E7D32))
        ) {
            Text(if (isRunning) "⏳ Çalışıyor..." else "🚀 Seçilen Projeyi Başlat", fontSize = 16.sp)
        }
    }
}

// GERÇEK ÇALIŞTIRMA (Box64 ve .NET Entegrasyonu)
fun runProject(context: Context, uri: Uri): String {
    val log = StringBuilder()
    try {
        // 1. Motoru (Runtime + Box64) hazırla
        val runtimeDir = RuntimeManager.prepareRuntime(context)
        log.append("Motor (Runtime + Box64) hazır.\n")

        // 2. Kullanıcının seçtiği dosyaları güvenli çalışma alanına kopyala
        val workDir = File(context.filesDir, "workspace")
        if (workDir.exists()) workDir.deleteRecursively()
        workDir.mkdirs()
        
        val rootDoc = DocumentFile.fromTreeUri(context, uri)
        if (rootDoc != null) {
            copyDocumentFileToDisk(context, rootDoc, workDir)
            log.append("Proje dosyaları çalışma alanına kopyalandı.\n")
        }

        // 3. Çalıştırılacak dosyayı bul (.exe öncelikli, sonra .dll)
        val exeFile = workDir.walk().firstOrNull { it.name.endsWith(".exe", ignoreCase = true) }
        val dllFile = workDir.walk().firstOrNull { it.name.endsWith(".dll", ignoreCase = true) }
        
        val box64 = File(runtimeDir, "box64")
        val dotnet = File(runtimeDir, "dotnet") // Runtime içinde dotnet host varsa

        if (exeFile != null) {
            log.append("Windows EXE bulundu: ${exeFile.name}\n")
            log.append("Box64 ile çalıştırılıyor...\n\n")
            
            if (!box64.exists()) return log.append("HATA: box64 bulunamadı.\n").toString()

            val pb = ProcessBuilder(box64.absolutePath, exeFile.absolutePath)
            pb.directory(workDir)
            
            val env = pb.environment()
            env["BOX64_LOG"] = "1"
            env["LD_LIBRARY_PATH"] = "${runtimeDir.absolutePath}:${workDir.absolutePath}"
            
            pb.redirectErrorStream(true)
            val process = pb.start()
            process.inputStream.bufferedReader().forEachLine { log.append("$it\n") }
            log.append("\nİşlem tamamlandı. Çıkış Kodu: ${process.waitFor()}")

        } else if (dllFile != null) {
            log.append(".NET DLL bulundu: ${dllFile.name}\n")
            log.append("CoreCLR ile çalıştırılıyor...\n\n")
            
            if (!dotnet.exists()) return log.append("HATA: dotnet host bulunamadı.\n").toString()

            val pb = ProcessBuilder(dotnet.absolutePath, dllFile.absolutePath)
            pb.directory(workDir)
            
            val env = pb.environment()
            env["DOTNET_ROOT"] = runtimeDir.absolutePath
            env["LD_LIBRARY_PATH"] = "${runtimeDir.absolutePath}:${workDir.absolutePath}"
            
            pb.redirectErrorStream(true)
            val process = pb.start()
            process.inputStream.bufferedReader().forEachLine { log.append("$it\n") }
            log.append("\nİşlem tamamlandı. Çıkış Kodu: ${process.waitFor()}")

        } else {
            log.append("Hata: Çalıştırılabilir .exe veya .dll bulunamadı.")
        }

    } catch (e: Exception) {
        log.append("\nÇalıştırma Hatası: ${e.message}\n")
        e.printStackTrace()
    }
    return log.toString()
}

// Seçilen klasördeki dosyaları kopyalayan yardımcı fonksiyon
fun copyDocumentFileToDisk(context: Context, source: DocumentFile, destDir: File) {
    for (file in source.listFiles()) {
        if (file.isDirectory) {
            val newDir = File(destDir, file.name ?: "unknown")
            newDir.mkdirs()
            copyDocumentFileToDisk(context, file, newDir)
        } else if (file.isFile) {
            val destFile = File(destDir, file.name ?: "unknown")
            context.contentResolver.openInputStream(file.uri)?.use { input ->
                destFile.outputStream().use { output ->
                    input.copyTo(output)
                }
            }
        }
    }
}
