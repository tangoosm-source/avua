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
import org.json.JSONObject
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
    var outputLog by remember { mutableStateOf("Sistem hazır.") }
    
    var currentProjectDir by remember { mutableStateOf<File?>(null) }
    var currentSafUri by remember { mutableStateOf<Uri?>(null) }
    var activeProcess by remember { mutableStateOf<Process?>(null) }
    
    var activePluginName by remember { mutableStateOf<String?>(null) }
    var projectSha256 by remember { mutableStateOf<String?>(null) }
    var commandInput by remember { mutableStateOf("") }

    var showNewProjectDialog by remember { mutableStateOf(false) }
    var newProjName by remember { mutableStateOf("") }
    var selectedTemplate by remember { mutableStateOf("dotnet-console") }

    val folderPicker = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.OpenDocumentTree()
    ) { uri ->
        uri?.let {
            currentSafUri = it
            currentProjectDir = null
            isAnalyzing = true
            outputLog = "Klasör analiz ediliyor...\n"
            files = emptyList()
            activePluginName = null
            projectSha256 = null
            
            scope.launch(Dispatchers.IO) {
                try {
                    val result = FolderAnalyzer.analyze(context, it)
                    val tempDir = File(context.cacheDir, "hash_temp")
                    if (tempDir.exists()) tempDir.deleteRecursively()
                    tempDir.mkdirs()
                    val rootDoc = DocumentFile.fromTreeUri(context, it)
                    if (rootDoc != null) copyDocumentFileToDisk(context, rootDoc, tempDir)
                    
                    val hash = ProjectHasher.generateProjectId(tempDir)
                    tempDir.deleteRecursively()

                    withContext(Dispatchers.Main) {
                        files = result
                        isAnalyzing = false
                        projectSha256 = hash
                        if (result.any { it.fileType == "plugin" }) {
                            activePluginName = "Eklenti Hazır"
                            outputLog += "🧩 Eklenti bağlandı!\n"
                        }
                    }
                } catch (e: Exception) {
                    withContext(Dispatchers.Main) {
                        isAnalyzing = false
                        outputLog = "Hata: ${e.message}"
                    }
                }
            }
        }
    }

    fun sendCommand(cmd: String) {
        val p = activeProcess
        if (p != null && p.isAlive) {
            try {
                p.outputStream.write("$cmd\n".toByteArray())
                p.outputStream.flush()
            } catch (e: Exception) { outputLog += "\nKomut hatası: ${e.message}" }
        }
    }

    fun startProject() {
        val dir = currentProjectDir
        val uri = currentSafUri
        if (dir == null && uri == null) return
        
        isRunning = true
        outputLog = "Başlatılıyor...\n"
        
        scope.launch(Dispatchers.IO) {
            var sourceDirToRun: File? = dir
            if (uri != null && dir == null) {
                val tempDir = File(context.cacheDir, "saf_run_temp")
                if (tempDir.exists()) tempDir.deleteRecursively()
                tempDir.mkdirs()
                val rootDoc = DocumentFile.fromTreeUri(context, uri)
                if (rootDoc != null) copyDocumentFileToDisk(context, rootDoc, tempDir)
                sourceDirToRun = tempDir
            }

            if (sourceDirToRun != null) {
                executeProject(context, sourceDirToRun, { activeProcess = it }, { line -> 
                    withContext(Dispatchers.Main) { outputLog += "$line\n" }
                }, {
                    withContext(Dispatchers.Main) { isRunning = false; activeProcess = null; outputLog += "\nTamamlandı." }
                })
            }
        }
    }

    Column(modifier = Modifier.fillMaxSize().padding(16.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Text("Avua Mobile", fontSize = 28.sp, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary)
        Spacer(modifier = Modifier.height(8.dp))

        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { folderPicker.launch(null) }, modifier = Modifier.weight(1f).height(48.dp), shape = RoundedCornerShape(12.dp)) {
                Text("📁 Klasör Seç", fontSize = 12.sp)
            }
            Button(onClick = { showNewProjectDialog = true }, modifier = Modifier.weight(1f).height(48.dp), colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF1976D2)), shape = RoundedCornerShape(12.dp)) {
                Text("✨ Yeni Proje", fontSize = 12.sp)
            }
        }

        if (projectSha256 != null) {
            Card(modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFE3F2FD))) {
                Column(modifier = Modifier.padding(12.dp)) {
                    Text("Proje Kimliği (SHA-256):", fontWeight = FontWeight.Bold, fontSize = 10.sp, color = Color(0xFF1565C0))
                    Text(projectSha256!!, fontSize = 10.sp, fontFamily = FontFamily.Monospace, maxLines = 2)
                }
            }
        }

        if (isAnalyzing) CircularProgressIndicator()

        LazyColumn(modifier = Modifier.weight(0.4f).padding(vertical = 4.dp)) {
            items(files) { file ->
                Card(modifier = Modifier.fillMaxWidth().padding(vertical = 2.dp), colors = CardDefaults.cardColors(containerColor = if (file.fileType == "plugin") Color(0xFFE8F5E9) else MaterialTheme.colorScheme.surface)) {
                    Row(modifier = Modifier.padding(8.dp), verticalAlignment = Alignment.CenterVertically) {
                        Text(file.icon, fontSize = 20.sp)
                        Spacer(modifier = Modifier.width(12.dp))
                        Column {
                            Text(file.name, fontWeight = FontWeight.SemiBold, fontSize = 12.sp)
                            Text(file.status, color = if (file.isCompatible) Color(0xFF2E7D32) else Color(0xFFC62828), fontSize = 10.sp)
                        }
                    }
                }
            }
        }

        Card(modifier = Modifier.fillMaxWidth().weight(0.3f).padding(vertical = 8.dp), colors = CardDefaults.cardColors(containerColor = Color.Black)) {
            LazyColumn(modifier = Modifier.padding(8.dp)) {
                item { Text(outputLog, color = Color.Green, fontSize = 11.sp, fontFamily = FontFamily.Monospace) }
            }
        }

        if (isRunning) {
            Row(modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp), horizontalArrangement = Arrangement.SpaceEvenly) {
                Button(onClick = { sendCommand(" ") }, modifier = Modifier.weight(1f).padding(2.dp)) { Text("SPACE", fontSize = 10.sp) }
                Button(onClick = { sendCommand("\n") }, modifier = Modifier.weight(1f).padding(2.dp)) { Text("ENTER", fontSize = 10.sp) }
                Button(onClick = { activeProcess?.destroy(); isRunning = false }, modifier = Modifier.weight(1f).padding(2.dp), colors = ButtonDefaults.buttonColors(containerColor = Color.Red)) { Text("STOP", fontSize = 10.sp) }
            }
            Row(modifier = Modifier.fillMaxWidth().padding(bottom = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                OutlinedTextField(value = commandInput, onValueChange = { commandInput = it }, modifier = Modifier.weight(1f), placeholder = { Text("Komut...", fontSize = 12.sp) })
                Spacer(modifier = Modifier.width(8.dp))
                Button(onClick = { sendCommand(commandInput); commandInput = "" }) { Text("Gönder", fontSize = 12.sp) }
            }
        }

        val btnColor = if (activePluginName != null) Color(0xFF1976D2) else Color(0xFF2E7D32)
        val btnText = if (isRunning) "⏳ Çalışıyor..." else "🚀 Projeyi Başlat"

        Button(onClick = { startProject() }, enabled = !isRunning && (currentProjectDir != null || currentSafUri != null), modifier = Modifier.fillMaxWidth().height(48.dp), colors = ButtonDefaults.buttonColors(containerColor = btnColor)) {
            Text(btnText, fontSize = 14.sp)
        }
    }

    if (showNewProjectDialog) {
        AlertDialog(
            onDismissRequest = { showNewProjectDialog = false },
            title = { Text("Yeni Proje Altyapısı") },
            text = {
                Column {
                    OutlinedTextField(value = newProjName, onValueChange = { newProjName = it }, label = { Text("Proje Adı") }, modifier = Modifier.fillMaxWidth())
                    Spacer(modifier = Modifier.height(12.dp))
                    Text("Şablon:", fontSize = 12.sp, fontWeight = FontWeight.Bold)
                    
                    listOf(
                        "dotnet-console" to ".NET Konsol",
                        "python" to "Python",
                        "hex" to "Hex (Makine Kodu)",
                        "assembly" to "Assembly (ARM64)"
                    ).forEach { (id, label) ->
                        Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                            RadioButton(selected = selectedTemplate == id, onClick = { selectedTemplate = id })
                            Text(label, fontSize = 14.sp)
                        }
                    }
                }
            },
            confirmButton = {
                TextButton(onClick = {
                    if (newProjName.isNotBlank()) {
                        val newDir = ProjectScaffolder.scaffold(context, newProjName, selectedTemplate)
                        files = FolderAnalyzer.analyzeLocal(newDir)
                        currentProjectDir = newDir
                        currentSafUri = null
                        projectSha256 = ProjectHasher.generateProjectId(newDir)
                        activePluginName = "Eklenti Hazır"
                        outputLog = "✨ Proje oluşturuldu: ${newDir.name}\n"
                        showNewProjectDialog = false
                        newProjName = ""
                    }
                }) { Text("Oluştur") }
            },
            dismissButton = { TextButton(onClick = { showNewProjectDialog = false }) { Text("İptal") } }
        )
    }
}

fun executeProject(
    context: Context, sourceDir: File, 
    onProcessStarted: (Process) -> Unit,
    onOutput: suspend (String) -> Unit,
    onFinish: suspend () -> Unit
) {
    try {
        val runtimeDir = RuntimeManager.prepareRuntime(context)
        onOutput("Motor hazır.")
        val workDir = File(context.filesDir, "workspace")
        if (workDir.exists()) workDir.deleteRecursively()
        workDir.mkdirs()
        sourceDir.copyRecursively(workDir, overwrite = true)
        
        val pluginFile = workDir.walk().firstOrNull { it.name == "avua-plugin.json" }
        val box64 = File(runtimeDir, "box64")
        val dotnet = File(runtimeDir, "dotnet")
        
        // Gömülü Toolchain (Clang) yolları
        val toolchainDir = File(runtimeDir, "toolchain")
        val clangBin = File(toolchainDir, "bin/clang")
        val clangLib = File(toolchainDir, "lib")

        if (pluginFile != null) {
            val json = JSONObject(pluginFile.readText())
            val pName = json.optString("name", "Bilinmeyen")
            val pType = json.optString("type", "dotnet")
            val pExec = json.optString("executable", "")
            val pArgs = json.optJSONArray("arguments")
            onOutput("Eklenti: $pName ($pType)")

            val argList = mutableListOf<String>()
            if (pArgs != null) for (i in 0 until pArgs.length()) argList.add(pArgs.getString(i))

            val targetFile = File(workDir, pExec)
            if (!targetFile.exists()) {
                onOutput("HATA: Dosya bulunamadı ($pExec).")
                return
            }

            var command: List<String> = emptyList()

            when (pType) {
                "windows-exe" -> command = listOf(box64.absolutePath, targetFile.absolutePath) + argList
                "dotnet" -> command = listOf(dotnet.absolutePath, targetFile.absolutePath) + argList
                "script" -> {
                    if (pExec.endsWith(".py")) command = listOf("python3", targetFile.absolutePath) + argList
                    else if (pExec.endsWith(".sh")) command = listOf("sh", targetFile.absolutePath) + argList
                    else command = listOf(targetFile.absolutePath) + argList
                }
                "hex" -> {
                    val hexText = targetFile.readText().replace(" ", "").replace("\n", "")
                    val binFile = File(workDir, "payload.bin")
                    val bytes = hexText.chunked(2).map { it.toInt(16).toByte() }.toByteArray()
                    binFile.writeBytes(bytes)
                    binFile.setExecutable(true)
                    command = listOf(binFile.absolutePath) + argList
                }
                "assembly" -> {
                    val outBin = File(workDir, "program_bin")
                    onOutput("Assembly derleniyor (gömülü clang)...")
                    // Gömülü clang'i kullan
                    val compilePb = ProcessBuilder(clangBin.absolutePath, targetFile.absolutePath, "-o", outBin.absolutePath)
                    compilePb.directory(workDir)
                    val env = compilePb.environment()
                    env["LD_LIBRARY_PATH"] = clangLib.absolutePath
                    env["PATH"] = "${toolchainDir.absolutePath}/bin:${env["PATH"]}"
                    compilePb.redirectErrorStream(true)
                    
                    val cProcess = compilePb.start()
                    cProcess.inputStream.bufferedReader().forEachLine { onOutput(it) }
                    if (cProcess.waitFor() != 0) {
                        onOutput("Derleme başarısız!")
                        return
                    }
                    outBin.setExecutable(true)
                    command = listOf(outBin.absolutePath) + argList
                }
            }

            if (command.isNotEmpty()) {
                val pb = ProcessBuilder(command)
                pb.directory(workDir)
                pb.environment()["DOTNET_ROOT"] = runtimeDir.absolutePath
                pb.environment()["LD_LIBRARY_PATH"] = "${runtimeDir.absolutePath}:${workDir.absolutePath}"
                pb.redirectErrorStream(true)
                val process = pb.start()
                onProcessStarted(process)
                process.inputStream.bufferedReader().forEachLine { onOutput(it) }
                process.waitFor()
            }
        } else {
            onOutput("Hata: avua-plugin.json bulunamadı.")
        }
    } catch (e: Exception) {
        onOutput("Çalıştırma Hatası: ${e.message}")
    } finally {
        onFinish()
    }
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
                destFile.outputStream().use { output -> input.copyTo(output) }
            }
        }
    }
}
