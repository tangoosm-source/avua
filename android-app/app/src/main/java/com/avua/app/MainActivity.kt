package com.avua.app

import android.content.Context
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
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
                        if (result.isEmpty()) {
                            outputLog += "Uyarı: Desteklenen dosya bulunamadı.\n(Örn: .csproj, .py, .bat olmalı)"
                        } else {
                            outputLog += "${result.size} adet dosya bulundu."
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
        Text("Windows Projelerini Telefonda Çalıştır", fontSize = 14.sp, color = Color.Gray, modifier = Modifier.padding(bottom = 16.dp))

        Button(
            onClick = { folderPicker.launch(null) },
            modifier = Modifier.fillMaxWidth().height(56.dp),
            shape = RoundedCornerShape(12.dp)
        ) {
            Text("📁 Klasör Seç ve Analiz Et", fontSize = 16.sp)
        }

        Spacer(modifier = Modifier.height(16.dp))

        if (isAnalyzing) {
            CircularProgressIndicator()
            Text("Analiz ediliyor, lütfen bekleyin...", modifier = Modifier.padding(top = 8.dp))
        }

        // Dosya Listesi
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

        // ÇIKTI EKRANI (Her zaman görünür)
        Card(
            modifier = Modifier.fillMaxWidth().height(140.dp).padding(vertical = 8.dp),
            colors = CardDefaults.cardColors(containerColor = Color.Black)
        ) {
            LazyColumn(modifier = Modifier.padding(8.dp)) {
                item { 
                    Text(
                        text = outputLog, 
                        color = Color.Green, 
                        fontSize = 12.sp, 
                        fontFamily = FontFamily.Monospace
                    ) 
                }
            }
        }

        // BAŞLAT BUTONU (Analiz bittiyse her zaman görünür)
        if (!isAnalyzing) {
            Button(
                onClick = {
                    val uri = selectedUri
                    if (uri == null) {
                        outputLog += "\nLütfen önce bir klasör seçin."
                        return@Button
                    }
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
}

// Projeyi kopyalayıp çalıştıran fonksiyon
fun runProject(context: Context, uri: Uri): String {
    val log = StringBuilder()
    try {
        val runtimeDir = RuntimeManager.prepareRuntime(context)
        log.append("Runtime hazır.\n")

        val workDir = File(context.filesDir, "workspace")
        if (workDir.exists()) workDir.deleteRecursively()
        workDir.mkdirs()
        
        val rootDoc = DocumentFile.fromTreeUri(context, uri)
        if (rootDoc != null) {
            copyDocumentFileToDisk(context, rootDoc, workDir)
            log.append("Dosyalar kopyalandı.\n")
        }

        val csproj = workDir.walk().firstOrNull { it.name.endsWith(".csproj") }
        if (csproj != null) {
            log.append("Proje bulundu: ${csproj.name}\n")
            log.append("Simülasyon: .NET derleyicisi (SDK) henüz tam entegre edilmedi.")
            // Gerçek çalıştırma kodu bir sonraki aşamada eklenecek
        } else {
            log.append("Hata: Desteklenen proje dosyası bulunamadı.")
        }
    } catch (e: Exception) {
        log.append("Çalıştırma Hatası: ${e.message}\n")
    }
    return log.toString()
}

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
