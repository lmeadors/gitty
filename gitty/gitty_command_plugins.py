import importlib.util
from pathlib import Path
from gitty import GittyCommand, Color


class GittyPlugins(GittyCommand):
    _title = 'plugins'
    _name = 'list installed plugins'
    _bindings = ['plugins']

    def __init__(self, context):
        # initialize the plugins array in the context
        context["plugins"] = []

        # look in the home directory and current directory for plugins
        self.register_plugins_at(Path.home().joinpath('.gitty'), context, 'home')
        self.register_plugins_at(Path.cwd().joinpath(".gitty"), context, 'local')

    @staticmethod
    def register_plugins_at(plugin_path, context, suffix):
        # plugin_path = directory.joinpath('plugins.py')
        if plugin_path.exists():
            index = 0
            for plugin_file in plugin_path.glob('*.py'):
                module_name = 'gitty_plugin_{0}_{1}'.format(suffix, index)
                index = index + 1
                spec = importlib.util.spec_from_file_location(module_name, plugin_file)
                plugin = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(plugin)
                plugin.register(context)
                context["plugins"].append(plugin.describe(context))

    def do_it(self, context):
        # print('available commands on branch "{}" are:'.format(Color.white_lt(context['current_branch'])))
        plugins = context["plugins"]
        print('Available plugins:')
        for plugin in plugins:
            print(' - ' + plugin)
