import setuptools

with open("README.md", "r") as fh:
    long_description = fh.read()

setuptools.setup(
    name="gitty",
    version="1.12.0.dev0",
    author="Larry Meadors",
    author_email="larry.meadors@elm-software.com",
    description="An alternate git workflow tool",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/lmeadors/gitty",
    packages=['gitty', 'plugin_samples'],
    # packages=setuptools.find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: Apache Software License",
        "Operating System :: OS Independent",
    ],
    include_package_data=True,
    package_data={
        "plugin_samples": ["plugin_samples/*.py"]
    },
    python_requires='>=3.11',
    scripts=['bin/gitty', 'bin/_gitty_completion.zsh', 'bin/gitty_completion.zsh'],
)
