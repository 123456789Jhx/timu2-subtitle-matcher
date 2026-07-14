<template>
  <div>
    <el-button @click="$router.push('/')" style="margin-bottom: 16px">← 返回</el-button>
    <h2>{{ task.title }} <el-tag :type="statusType(task.status)">{{ task.status }}</el-tag></h2>

    <!-- 片段列表 -->
    <el-card v-for="(seg, i) in task.segments" :key="seg.id" style="margin-bottom: 12px">
      <div style="display: flex; align-items: flex-start; gap: 12px">
        <el-tag type="info" style="margin-top: 4px">#{{ i + 1 }}</el-tag>
        <div style="flex: 1">
          <div v-if="editingId !== seg.id" style="white-space: pre-wrap; margin-bottom: 8px">{{ seg.text }}</div>
          <el-input v-else v-model="editText" type="textarea" :rows="2" style="margin-bottom: 8px" />

          <div style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap">
            <el-tag v-for="kw in seg.keywords" :key="kw" size="small" type="warning">{{ kw }}</el-tag>
            <el-button size="small" v-if="editingId !== seg.id" @click="startEdit(seg)">编辑</el-button>
            <el-button size="small" type="primary" v-if="editingId === seg.id" @click="saveEdit(seg.id)">保存</el-button>
            <el-button size="small" v-if="editingId === seg.id" @click="editingId = 0">取消</el-button>
          </div>
        </div>
      </div>
    </el-card>

    <div v-if="!task.segments?.length" style="text-align: center; color: #999; padding: 40px">
      暂无片段，任务可能正在处理中或解析失败
    </div>

    <div style="margin-top: 20px" v-if="task.segments?.length">
      <el-button type="success" @click="$router.push(`/task/${task.id}/matches`)">
        开始素材匹配 →
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { fetchTask, updateSegment } from '../api'

const route = useRoute()
const id = route.params.id
const task = ref({ title: '', status: '', segments: [] })
const editingId = ref(0)
const editText = ref('')

const load = async () => {
  try { task.value = await fetchTask(id) } catch (e) { console.error(e) }
}
const startEdit = (seg) => { editingId.value = seg.id; editText.value = seg.text }
const saveEdit = async (id) => {
  try {
    await updateSegment(id, { text: editText.value })
    ElMessage.success('保存成功')
    editingId.value = 0
    load()
  } catch (e) { ElMessage.error('保存失败') }
}
const statusType = (s) => ({ done: 'success', processing: 'warning', failed: 'danger', pending: '' }[s] || '')

onMounted(load)
</script>
