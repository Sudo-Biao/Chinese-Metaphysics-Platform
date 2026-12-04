import React, { Component } from 'react'
import PageState from './PageState'

export default class ModuleErrorBoundary extends Component {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  render() {
    if (!this.state.failed) return this.props.children
    return <div className="page-body"><PageState title={`${this.props.name || '当前模块'}暂未正常显示`} alert
      onRetry={() => window.location.reload()} retryLabel="重新加载页面">
      模块资源或显示数据出现异常。顶部导航仍可使用，其他模块不受影响。重新加载会清除本页尚未保存的输入。
    </PageState></div>
  }
}
