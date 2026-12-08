package ai.traceback.android.core.storage

import android.content.Context
import androidx.work.Constraints
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.WorkManager

fun enqueueLocationSync(context: Context) {
    val work = OneTimeWorkRequestBuilder<QueueSyncWorker>()
        .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build())
        .build()
    WorkManager.getInstance(context).enqueueUniqueWork("location-upload-queue", ExistingWorkPolicy.KEEP, work)
}
