def classFactory(iface):
    from .nru_plugin import NRUPlugin
    return NRUPlugin(iface)