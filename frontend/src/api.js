import axios from 'axios'
export const api=axios.create({baseURL:import.meta.env.VITE_API_BASE_URL || '/api/v1',timeout:130000})
api.interceptors.request.use(config=>{
  const token=sessionStorage.getItem('devopspilot-token')
  if(token)config.headers.Authorization='Bearer '+token
  return config
})
export async function call(path,method='GET',data){
  try {return (await api.request({url:path,method,data})).data}
  catch(error){
    const status=error.response?.status
    if(status===401 && !path.startsWith('/auth/'))window.dispatchEvent(new Event('session-expired'))
    const detail=error.response?.data?.detail
    throw new Error(typeof detail==='string'?detail:status===422?'Check the form fields and try again.':status?'Request failed ('+status+').':'Cannot reach the backend. Check that it is running.')
  }
}
export const projectPath=(id,suffix='')=>'/projects/'+encodeURIComponent(id)+suffix
