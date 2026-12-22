import os
from pathlib import Path

from gitty.gitty_command import *
import sys

from gitty.gitty_git_api import GitAPI


def setup(context):

    # look for .gittyrc files - they can live in 2 places:
    # - the user's home directory
    # - the current working directory (CWD)
    # if both exist and define overlapping values, the one in the CWD is used
    # these are the global defaults
    if 'git_api' not in context:
        context['executor'] = CommandExecutor()
        context['git_api'] = GitAPI(context["executor"])

    # every command needs a git working tree - say so plainly instead of failing later
    if not context['git_api'].is_inside_work_tree(context):
        sys.exit('gitty: not inside a git working tree - run it from a git repository')

    # a fresh repo has no branch yet to read or branch from
    if not context['git_api'].has_commits(context):
        sys.exit('gitty: this repository has no commits yet - make a first commit, then run gitty again')

    grc_config = {
        'task_prefix': 'tasks',
        'release_prefix': 'releases'
    }
    home_config_location = os.path.join(Path.home(), ".gittyrc")
    git_api = context['git_api']
    local_config_location = '/'.join([(git_api.get_root_path(context)), ".gittyrc"])
    read_gittyrc(home_config_location, grc_config)
    read_gittyrc(local_config_location, grc_config)

    # if len(grc_config) == 0:
    #     print(
    #         "no config files found at '{}' or '{}', using defaults.".format(
    #             home_config_location, local_config_location
    #         )
    #     )

    resolve_trunk(grc_config, git_api, context)

    context.update(grc_config)
    # print(context)

    # get any CLI switches in the context:
    # look at any parameter that starts with '--', and if the NEXT parameter doesn't
    # start with '--', assume it's the value for this parameter
    argc = len(sys.argv)
    for i in range(argc):
        param = sys.argv[i]
        if param.startswith('--'):
            param = param[2:]
            if i + 1 < argc:
                next_value = sys.argv[i + 1]
                if next_value.startswith('--'):
                    value = True
                else:
                    value = next_value
            else:
                value = True
            # print('{} = {}'.format(param, value))
            context[param] = value

    if len(sys.argv) > 1:
        # figure out the command - find the first value that does not start with '--' and isn't after one that does...
        i = 1
        while i < len(sys.argv) and 'command' not in context:
            if not sys.argv[i].startswith('--'):
                context['command'] = sys.argv[i]
                i += 1
            else:
                # this one started with '--', so skip it AND the following value
                i += 2

    # if there's no command set now, default it to 'head'
    context['command'] = context.get('command', 'head')

    if context.get('no_color', False):
        Color.disable_color()

    command_setup(context)

    return context


def read_gittyrc(location, grc_config):
    # key=value lines; blank lines and # comments are skipped, and a value may contain '='
    if not os.path.exists(location):
        return grc_config
    with open(location) as f:
        for number, line in enumerate(f, start=1):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            if '=' not in line:
                sys.exit('gitty: {} line {}: expected key=value, got "{}"'.format(location, number, line))
            key, val = line.split('=', 1)
            grc_config[key.strip()] = val.strip()
    return grc_config


def resolve_trunk(grc_config, git_api, context):
    # a trunk set in a .gittyrc always wins; otherwise ask the repo, and fall back to
    # 'master' (the historical default) when the repo doesn't say
    if 'trunk' not in grc_config:
        grc_config['trunk'] = git_api.get_default_branch(context) or 'master'
    return grc_config


def command_handler(context):

    # if we get here and this isn't set yet, default it to False
    context['dry_run'] = context.get('dry_run', False)

    # show some minimal context info
    if len(context['tags_on_commit']) > 0:
        tags = '(tags: {})'.format(Color.green(context['tags_on_commit']))
    else:
        tags = ''
    print(
        'current branch:            {} {}'.format(
            Color.green(context['current_branch']),
            tags
        )
    )
    print(
        'project type / version:    {} / {}'.format(
            Color.green(context['project_type'].get_name()),
            Color.green(context.get('current_version', 'unknown'))
        )
    )

    if context['dry_run']:
        dry_run = (Color.red_lt('(dry run)'))
    else:
        dry_run = ''

    print(
        'command name:              {} {}'.format(
            Color.green(context['command']),
            dry_run
        )
    )

    # look for a command object for this command...
    for value in context["commands"]:
        if value.is_called(context):
            if value.is_available(context):
                # we found one that is available for this context - do it then return what it returns
                return value.do_it(context)
            else:
                print('command "{}" is not available in this context.'.format(Color.red_lt(value._title)))
