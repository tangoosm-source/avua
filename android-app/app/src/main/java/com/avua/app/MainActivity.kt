package com.avua.app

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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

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
    var selectedFolder by remember { mutableStateOf<Uri?>(null) }
    var files by remember { mutableStateOf<List<DetectedFile>>(emptyList()) }
    var isAnalyzing by remember { mutableStateOf(false) }

    val folderPicker = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.OpenDocumentTree()
    ) { uri ->
        uri?.let {
            selectedFolder = it
            isAnalyzing = true
            // Analizi arka planda yap
            kotlinx.coroutines.GlobalScope.launch(Dispatchers.IO) {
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
        Text(
            text = "Avua Mobile",
            fontSize = 28.sp,
            fontWeight = FontWeight.Bold,
            color = MaterialTheme.colorScheme.primary
        )
        Text(
            text = "Windows Projelerini Telefonda Çalıştır",
            fontSize = 14.sp,
            color = Color.Gray,
            modifier = Modifier.padding(bottom = 24.dp)
        )

        Button(
            onClick = { folderPicker.launch(null) },
            modifier = Modifier.fillMaxWidth().height(56.dp),
            shape = RoundedCornerShape(12.dp)
        ) {
            Text("📁 Klasör Seç ve Analiz Et", fontSize = 16.sp)
        }

        Spacer(modifier = Modifier.height(24.dp))

        if (isAnalyzing) {
            CircularProgressIndicator()
            Text("Dosyalar analiz ediliyor...", modifier = Modifier.padding(top = 8.dp))
        }

        LazyColumn(modifier = Modifier.weight(1f)) {
            items(files) { file ->
                Card(
                    modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp),
                    elevation = CardDefaults.cardElevation(defaultElevation = 2.dp)
                ) {
                    Row(
                        modifier = Modifier.padding(16.dp),
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text(text = file.icon, fontSize = 32.sp)
                        Spacer(modifier = Modifier.width(16.dp))
                        Column {
                            Text(text = file.name, fontWeight = FontWeight.SemiBold)
                            Text(
                                text = file.status,
                                color = if (file.isCompatible) Color(0xFF2E7D32) else Color(0xFFC62828),
                                fontSize = 13.sp
                            )
                        }
                    }
                }
            }
        }

        if (files.isNotEmpty()) {
            Button(
                onClick = { 
                    // TODO: RuntimeManager ile .NET çalıştırma mantığı eklenecek
                    // ProcessBuilder kullanılacak
                },
                modifier = Modifier.fillMaxWidth().height(56.dp),
                colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF2E7D32))
            ) {
                Text("🚀 Seçilen Projeyi Başlat", fontSize = 16.sp)
            }
        }
    }
}
