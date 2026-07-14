<template>
  <div>
    <h2>字幕解析</h2>

    <!-- 输入区 -->
    <el-card style="margin-bottom: 20px">
      <template #header>粘贴字幕文本</template>
      <el-form>
        <el-form-item label="任务名称">
          <el-input v-model="title" placeholder="如：产品发布会口播" style="width: 400px" />
        </el-form-item>
        <el-form-item label="字幕内容">
          <el-input v-model="rawText" type="textarea" :rows="8"
            placeholder="在此粘贴字幕文本...&#10;支持多行文字，AI将自动按语义分段" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="submit" :loading="submitting">
            提交解析
          </el-button>
          <el-tag v-if="apiStatus" :type="apiStatus === 'ok' ? 'success' : 'danger'" style="margin-left: 12px">
            AI服务: {{ apiStatus === 'ok' ? '正常 (DeepSeek)' : '降级 (关键词匹配)' }}
          </el-tag>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 任务列表 -->
    <h3>历史任务</h3>
    <el-table :data="tasks" v-loading="loading" empty-text="暂无任务">
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="title" label="名称" />
      <el-table-column label="状态" width="120">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)">{{ row.status }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="片段数" width="80">
        <template #default="{ row }">{{ row.segments?.length || 0 }}</template>
      </el-table-column>
      <el-table-column label="创建时间" width="180">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="200">
        <template #default="{ row }">
          <el-button size="small" @click="$router.push(`/task/${row.id}`)">查看片段</el-button>
          <el-button size="small" type="success" @click="$router.push(`/task/${row.id}/matches`)"
            :disabled="!row.segments?.length">匹配素材</el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { parseSubtitles, fetchTasks } from '../api'

const title = ref('')
const rawText = ref('')
const tasks = ref([])
const loading = ref(false)
const submitting = ref(false)
const apiStatus = ref('')

const submit = async () => {
  if (!rawText.value.trim()) return ElMessage.warning('请粘贴字幕文本')
  submitting.value = true
  try {
    const task = await parseSubtitles({ title: title.value || '未命名任务', raw_text: rawText.value })
    ElMessage.success(`解析完成！共 ${task.segments?.length || 0} 个片段`)
    if (task.segments?.length && task.segments[0].keywords?.length) {
      apiStatus.value = 'ok'
    } else {
      apiStatus.value = 'fallback'
    }
    rawText.value = ''
    title.value = ''
    load()
  } catch (e) {
    ElMessage.error('解析失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    submitting.value = false
  }
}

const load = async () => {
  loading.value = true
  try { tasks.value = await fetchTasks() } catch (e) { console.error(e) }
  finally { loading.value = false }
}

const statusType = (s) => ({ done: 'success', processing: 'warning', failed: 'danger', pending: '' }[s] || '')
const formatTime = (t) => t ? new Date(t).toLocaleString('zh-CN') : '-'

onMounted(load)
</script>
