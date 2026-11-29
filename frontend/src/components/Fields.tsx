import type { Fields as FieldsType } from '../types'

const numeric = new Set(['salary', 'graduation_year', 'cgpa', 'backlogs', 'internship_count', 'project_count'])
const secret = new Set(['password', 'confirm_password', 'current_password', 'new_password'])
const autocomplete: Record<string, string> = { username: 'username', email: 'email', confirm_password: 'new-password', current_password: 'current-password', new_password: 'new-password', company: 'organization' }
export function Fields({ fields, names }: { fields: FieldsType; names: string[] }) {
  return <>{names.map(name => {
    const field = fields[name]
    if (!field) return null
    const id = `field-${name}`
    return <div className="field" key={name}><label htmlFor={id}>{field.label}</label>
      {field.choices ? <select id={id} name={name} defaultValue={String(field.value ?? '')} aria-invalid={field.errors.length > 0}>{field.choices.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select>
        : name === 'notes' ? <textarea id={id} name={name} defaultValue={String(field.value ?? '')} rows={4} maxLength={500} aria-invalid={field.errors.length > 0}/>
        : <input id={id} name={name} type={secret.has(name) ? 'password' : name === 'email' ? 'email' : numeric.has(name) ? 'number' : 'text'} step={name === 'cgpa' ? '.01' : undefined} autoComplete={name === 'password' ? names.includes('confirm_password') ? 'new-password' : 'current-password' : autocomplete[name]} defaultValue={secret.has(name) ? '' : String(field.value ?? '')} aria-invalid={field.errors.length > 0}/>}
      {field.errors.map((error, index) => <span className="field-error" key={index}>{error}</span>)}
    </div>
  })}</>
}
