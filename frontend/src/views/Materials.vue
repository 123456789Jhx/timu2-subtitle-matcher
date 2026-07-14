<template>
  <div>
    <h2>素材库</h2>

    <!-- 搜索和上传 -->
    <div style="display: flex; gap: 16px; margin-bottom: 20px; align-items: center">
      <el-input v-model="search" placeholder="搜索素材..." style="width: 300px" @input="load" clearable />
      <el-upload :http-request="customUpload" :show-file-list="false" accept="image/*,video/*">
        <el-button type="primary">上传素材</el-button>
      </el-upload>
    </div>

    <!-- 素材网格 -->
    <el-row :gutter="16">
      <el-col :span="6" v-for="m in filteredMaterials" :key="m.id" style="margin-bottom: 16px">
        <el-card shadow="hover" :body-style="{ padding: '12px' }">
          <img :src="m.file_path" style="width: 100%; height: 160px; object-fit: cover; border-radius: 4px" />
          <div style="margin-top: 8px">
            <div style="font-weight: bold" v-if="editingId !== m.id">{{ m.title }}</div>
            <el-input v-else v-model="editTitle" size="small" style="margin-bottom: 4px" />
            <div style="margin-top: 6px">
              <el-tag v-for="tag in m.tags" :key="tag" size="small" style="margin-right: 4px">{{ tag }}</el-tag>
            </div>
            <div style="margin-top: 6px">
              <el-tag v-for="kw in m.keywords" :key="kw" size="small" type="warning" style="margin-right: 4px">{{ kw }}</el-tag>
            </div>
            <div style="margin-top: 8px; display: flex; gap: 4px">
              <el-button v-if="editingId !== m.id" size="small" @click="startEdit(m)">编辑</el-button>
              <el-button v-if="editingId === m.id" size="small" type="primary" @click="saveEdit(m.id)">保存</el-button>
              <el-button v-if="editingId === m.id" size="small" @click="editingId = 0">取消</el-button>
              <el-button size="small" type="danger" @click="doDelete(m.id)">删除</el-button>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <div v-if="!filteredMaterials.length" style="text-align: center; color: #999; padding: 40px">
      暂无素材，请上传或检查搜索条件
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { fetchMaterials, uploadMaterial, updateMaterial, deleteMaterial } from '../api'

const materials = ref([])
const search = ref('')
const editingId = ref(0)
const editTitle = ref('')

const filteredMaterials = computed(() => {
  if (!search.value) return materials.value
  const q = search.value.toLowerCase()
  return materials.value.filter(m =>
    m.title.toLowerCase().includes(q) ||
    m.tags.some(t => t.toLowerCase().includes(q)) ||
    m.keywords.some(k => k.toLowerCase().includes(q))
  )
})

const load = async () => {
  try { materials.value = await fetchMaterials(search.value) } catch (e) { console.error(e) }
}

const customUpload = async (options) => {
  const fd = new FormData()
  fd.append('file', options.file)
  fd.append('title', options.file.name)
  try {
    const result = await uploadMaterial(fd)
    ElMessage.success(`上传成功！AI自动标签: ${result.tags?.join(', ') || '无'}`)
    load()
  } catch (e) {
    ElMessage.error('上传失败')
  }
}

const startEdit = (m) => { editingId.value = m.id; editTitle.value = m.title }
const saveEdit = async (id) => {
  try {
    const m = materials.value.find(x => x.id === id)
    await updateMaterial(id, { title: editTitle.value, tags: m.tags, keywords: m.keywords })
    ElMessage.success('更新成功')
    editingId.value = 0
    load()
  } catch (e) { ElMessage.error('更新失败') }
}

const doDelete = async (id) => {
  try {
    await ElMessageBox.confirm('确定删除该素材？', '确认', { type: 'warning' })
    await deleteMaterial(id)
    ElMessage.success('删除成功')
    load()
  } catch (e) { /* cancelled */ }
}

onMounted(load)
</script>
