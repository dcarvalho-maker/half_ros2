// Shared by the native ROS 2 console and the browser simulator.
// Explicit links win, then the browser's ordered preferences, then English.
export function supportedLanguage(tag){
  const code=typeof tag==='string'?tag.trim().toLowerCase().split(/[-_]/)[0]:''
  return code==='fr'||code==='en'?code:undefined
}

export function preferredLanguage(search,preferences,primary){
  const explicit=supportedLanguage(new URLSearchParams(search).get('lang'))
  if(explicit)return explicit
  for(const tag of preferences||[]){
    const language=supportedLanguage(tag)
    if(language)return language
  }
  return supportedLanguage(primary)||'en'
}
