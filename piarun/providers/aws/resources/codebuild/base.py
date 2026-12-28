"""CodeBuild: the build projects of every Region."""
from piarun.providers.aws import Regions
from piarun.providers.aws.resources.codebuild.build_projects import BuildProjects


class CodeBuild(Regions):
    _children = [(BuildProjects, 'build_projects')]

    def __init__(self, facade):
        super().__init__('codebuild', facade)
