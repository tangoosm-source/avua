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
    var outputLog by remember { mutableStateOf("") }
    var selectedUri by remember { mutableStateOf<Uri?>(null) }

    val folderPicker = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.OpenDocumentTree()
    ) { uri ->
        uri?.let {
            selectedUri = it
            isAnalyzing = true
            outputLog = ""
            scope.launch(Dispatchers.IO) {
                val result = FolderAnalyzer.analyze(context, it)
                withContext(Dispatchers.Main) {
                    files = result
                    isAnalyzing = false
                }
            }
        }
    }

    Column(
        modifier = Modifier.fillMaxSize().padding(16.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Text("Avua Mobile", fontSize = 28.sp, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary)
        Text("Windows Projelerini Telefonda Çalıştır", fontSize = 14.sp, color = Color.Gray, modifier = Modifier.padding(bottom = 16.dp))

        Button(
            onClick = { folderPicker.launch(null) },
            modifier = Modifier.fillMaxWidth().height(56.dp),
            shape = RoundedCornerShape(12.dp)
        ) {
            Text("📁 Klasör Seç ve Analiz Et", fontSize = 16.sp)
        }

        Spacer(modifier = Modifier.height(16.dp))

        if (isAnalyzing || isRunning) {
            CircularProgressIndicator()
            Text(if (isAnalyzing) "Analiz ediliyor..." else "Çalıştırılıyor (Bu işlem biraz sürebilir)...", modifier = Modifier.padding(top = 8.dp))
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

        // ÇIKTI EKRANI (Terminal Logu)
        if (outputLog.isNotEmpty()) {
            Card(modifier = Modifier.fillMaxWidth().height(150.dp).padding(vertical = 8.dp), colors = CardDefaults.cardColors(containerColor = Color.Black)) {
                LazyColumn(modifier = Modifier.padding(8.dp)) {
                    item { Text(outputLog, color = Color.Green, fontSize = 11.sp, fontFamily = androidx.compose.ui.text.font.FontFamily.Monospace) }
                }
            }
        }

        if (files.isNotEmpty() && !isRunning) {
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
                modifier = Modifier.fillMaxWidth().height(56.dp),
                colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF2E7D32))
            ) {
                Text("🚀 Seçilen Projeyi Başlat", fontSize = 16.sp)
            }
        }
    }
}

// Projeyi kopyalayıp çalıştıran fonksiyon
fun runProject(context: Context, uri: Uri): String {
    val log = StringBuilder()
    try {
        // 1. Runtime'ı hazırla
        val runtimeDir = RuntimeManager.prepareRuntime(context)
        log.append("Runtime hazır: ${runtimeDir.absolutePath}\n")

        // 2. Seçilen klasörü uygulamanın güvenli alanına kopyala
        val workDir = File(context.filesDir, "workspace")
        if (workDir.exists()) workDir.deleteRecursively()
        workDir.mkdirs()
        
        val rootDoc = DocumentFile.fromTreeUri(context, uri)
        if (rootDoc != null) {
            copyDocumentFileToDisk(context, rootDoc, workDir)
            log.append("Dosyalar kopyalandı.\n")
        } else {
            return log.append("Hata: Klasör okunamadı.\n").toString()
        }

        // 3. .NET projesini bul (csproj) veya doğrudan çalıştırılacak dll'i bul
        val csproj = workDir.walk().firstOrNull { it.name.endsWith(".csproj") }
        
        val dotnetBin = File(runtimeDir, "dotnet") // Veya Avua.Cli gibi derlenmiş uygulama host'u
        
        // Çalıştırma komutu (Şimdilik sadece csproj bulunduysa çalıştırma simülasyonu)
        // Not: Gerçek .NET derlemesi için Android'de dotnet CLI'ın çalışması gerekir.
        if (csproj != null) {
            log.append("Proje bulundu: ${csproj.name}\n")
            log.append("NOT: .NET derleyicisi (SDK) henüz APK içine gömülmedi.\n")
            log.append("Şu an sadece runtime hazır. Sonraki adımda derleyici eklenecek.")
            
            // Örnek ProcessBuilder çağrısı:
            /*
            val pb = ProcessBuilder("$dotnetBin", "run", "--project", csproj.absolutePath)
            pb.directory(workDir)
            pb.environment()["DOTNET_ROOT"] = runtimeDir.absolutePath
            pb.redirectErrorStream(true)
            val process = pb.start()
            val reader = process.inputStream.bufferedReader()
            reader.forEachLine { log.append("$it\n") }
            process.waitFor()
            */
        } else {
            log.append("Hata: Desteklenen proje dosyası (.csproj) bulunamadı.")
        }

    } catch (e: Exception) {
        log.append("Çalıştırma Hatası: ${e.message}\n")
    }
    return log.toString()
}

// SAF (Storage Access Framework) üzerinden klasörü kopyalayan yardımcı fonksiyon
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
